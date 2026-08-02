import os
import base64
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from local .env file
load_dotenv()

# Set up dynamic path mapping for templates inside Vercel serverless environments
current_dir = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.abspath(os.path.join(current_dir, '..', 'templates'))

app = Flask(__name__, template_folder=template_dir)

# Clean initialization of the Groq Client connection
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/pantry', methods=['POST'])
def unified_diet_planner():
    if not client:
        return jsonify({"error": "Missing configured GROQ_API_KEY in server configurations."}), 500
        
    persona = request.form.get('persona', 'Dormant/Sedentary')
    diet_type = request.form.get('diet_type', 'Meat Eater')
    cuisine = request.form.get('cuisine', 'Standard American')
    effort = request.form.get('effort', 'Medium (30 mins)')
    text_ingredients = request.form.get('ingredients', '')
    excluded_ingredients = request.form.get('excluded_ingredients', '')
    image_file = request.files.get('pantry_image')
    
    # Extract structural list arrays for manual identification references
    corrected_names = request.form.getlist('corrected_names')
    corrected_files = request.files.getlist('corrected_images')
    
    json_instructions = """
    You must respond ONLY with a raw, valid JSON object matching this exact structure.
    Do not use markdown hashtag headers (#, ##, ###, etc.) anywhere in any text field - use bold text (**like this**) for emphasis instead.
    IMPORTANT: every example value below (numbers, sample text) is a FORMAT EXAMPLE ONLY. Calculate real, plan-specific numbers every time based on THIS user's persona, goal, and generated menu - never copy an example number like "140g" verbatim. Two different requests should almost never produce identical macro numbers unless the request is genuinely identical.
    {
      "macros": {
         "protein": "<calculated grams for this exact plan, formatted like '132g'>",
         "carbs": "<calculated grams for this exact plan, formatted like '198g'>",
         "fats": "<calculated grams for this exact plan, formatted like '58g'>"
      },
      "menu": {
         "breakfast": "A single plain text sentence describing the breakfast meal.",
         "lunch": "A single plain text sentence describing the lunch meal.",
         "dinner": "A single plain text sentence describing the dinner meal."
      },
      "ingredient_analysis": [
        {
          "name": "Ingredient Name",
          "status": "Good",
          "reasoning": "Nutritional reasoning."
        }
      ],
      "recipes": [
        {
          "meal": "Breakfast",
          "title": "Recipe title - must match the breakfast dish described in menu.breakfast above",
          "prep_time": "5 mins",
          "cook_time": "0 mins",
          "ingredients": ["ingredient with amount", "ingredient with amount"],
          "steps": ["First step.", "Second step."]
        },
        {
          "meal": "Lunch",
          "title": "Recipe title - must match the lunch dish described in menu.lunch above",
          "prep_time": "10 mins",
          "cook_time": "15 mins",
          "ingredients": ["ingredient with amount"],
          "steps": ["First step.", "Second step."]
        },
        {
          "meal": "Dinner",
          "title": "Recipe title - must match the dinner dish described in menu.dinner above",
          "prep_time": "10 mins",
          "cook_time": "20 mins",
          "ingredients": ["ingredient with amount"],
          "steps": ["First step.", "Second step."]
        }
      ],
      "shopping_list": ["ingredient 1", "ingredient 2"]
    }
    The "recipes" array must always contain EXACTLY 3 entries - one each for Breakfast, Lunch, and Dinner, in that order - never fewer. Each recipe must be the SAME dish already named in the matching "menu" field for that meal, just with full prep/cook time, ingredients, and steps added - never invent a different dish for the recipe than what's already in the menu.
    """

    # Explicit, unambiguous dietary rules so the model reliably respects the user's selection
    diet_rules = {
        "Vegan": "The user is Vegan. The plan must contain ZERO meat, poultry, fish, seafood, dairy, eggs, or honey. Use only plant-based ingredients and substitutions.",
        "Vegetarian": "The user is Vegetarian. The plan must contain ZERO meat, poultry, fish, or seafood. Dairy and eggs are allowed.",
        "Meat Eater": "The user eats meat and has no plant-based restrictions."
    }
    diet_instruction = diet_rules.get(diet_type, "No specific dietary restriction was provided.")

    exclusion_instruction = (
        f"The user does NOT want the following ingredients used anywhere in the plan - "
        f"exclude them completely from the menu, recipes, and shopping list, and suggest "
        f"substitutions where relevant: {excluded_ingredients}. "
        if excluded_ingredients else ""
    )

    base_instructions = (
        f"You are NutriCraft AI. Create a personalized plan "
        f"matching parameters: Persona={persona}, Dietary Preference={diet_type}, Cuisine={cuisine}, Effort={effort}. "
        f"{diet_instruction} "
        f"{exclusion_instruction}"
        f"{json_instructions}"
    )
    
    # Build dynamic multi-modal message arrays
    messages_content = []
    text_payload = f"{base_instructions} Active input item labels: {text_ingredients if text_ingredients else 'None provided.'}"
        
    messages_content.append({"type": "text", "text": text_payload})
    
    use_vision_model = False
    
    if image_file and image_file.filename != '':
        use_vision_model = True
        encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
        messages_content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/jpeg;base64,{encoded_image}"
            }
        })

    # Process training adjustment images dynamically
    for idx, img in enumerate(corrected_files):
        if img and img.filename != '':
            use_vision_model = True
            label = corrected_names[idx] if idx < len(corrected_names) else "Unlabeled Training Sample"
            encoded_ref = base64.b64encode(img.read()).decode('utf-8')
            
            messages_content.append({
                "type": "text",
                "text": f"Reference Training Specimen Pair - The following image shows exactly: {label}"
            })
            messages_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{encoded_ref}"
                }
            })

    # ---------------------------------------------------------
    # OFFICIAL ACTIVE GROQ MODELS:
    # Vision Model: qwen/qwen3.6-27b   (reasoning model - thinking mode disabled below)
    # Text Model:   openai/gpt-oss-120b (reasoning model - reasoning kept low/hidden)
    #
    # NOTE: llama-3.3-70b-versatile is deprecated by Groq, shutting down 08/16/26,
    # so the text-only path now uses openai/gpt-oss-120b instead.
    # ---------------------------------------------------------
    if use_vision_model:
        active_model = "qwen/qwen3.6-27b"
        messages = [{"role": "user", "content": messages_content}]
        # Both qwen3.6-27b and gpt-oss-120b are reasoning models. Left unconfigured,
        # their internal <think>...</think> reasoning tokens can bleed into the JSON
        # mode output and intermittently trip Groq's JSON validator (this is the
        # cause of the "json_validate_failed" / empty failed_generation error).
        # reasoning_effort="none" turns off thinking mode entirely for this model,
        # since identifying pantry items and filling out a JSON template doesn't
        # need multi-step reasoning. reasoning_format="hidden" is a second safety
        # net so that even if reasoning is produced, it never lands in `content`.
        reasoning_kwargs = {"reasoning_effort": "none", "reasoning_format": "hidden"}
    else:
        payload_text = (
            f"{base_instructions} Active inventory elements provided: "
            f"{text_ingredients if text_ingredients else 'No physical items provided.'}"
        )
        messages = [{"role": "user", "content": payload_text}]
        active_model = "openai/gpt-oss-120b"
        # gpt-oss-120b doesn't support reasoning_effort="none", so "low" is the
        # closest equivalent - minimal reasoning, kept out of the JSON via reasoning_format.
        reasoning_kwargs = {"reasoning_effort": "low", "reasoning_format": "hidden"}

    def fix_escaped_whitespace(value):
        # Groq's JSON mode occasionally double-escapes whitespace - it writes the two
        # literal characters backslash+n instead of an actual line break, which survives
        # json.loads() as a real, valid (but wrong) string and shows up as visible "\n"
        # text in the UI instead of a line break. Clean that up recursively so markdown
        # bullet/numbered lists actually render as lists.
        if isinstance(value, str):
            return value.replace('\\n', '\n').replace('\\t', '\t')
        if isinstance(value, list):
            return [fix_escaped_whitespace(v) for v in value]
        if isinstance(value, dict):
            return {k: fix_escaped_whitespace(v) for k, v in value.items()}
        return value

    def call_groq():
        try:
            completion = client.chat.completions.create(
                model=active_model,
                messages=messages,
                response_format={"type": "json_object"},
                # 3 full recipes (title, prep/cook time, ingredients, steps) are now
                # always required, so this needs comfortable headroom above the default.
                max_completion_tokens=4096,
                **reasoning_kwargs
            )
        except TypeError as sdk_error:
            # The installed `groq` package predates support for max_completion_tokens /
            # reasoning_effort / reasoning_format (added around SDK v0.30+). Rather than
            # hard-failing every request until the environment is fixed, fall back to a
            # plain call so the app keeps working - but this loses the fix for the
            # intermittent JSON-validation error, so this is a safety net, not a real
            # substitute for upgrading. Run: pip install --upgrade groq
            print(f"[groq SDK outdated, falling back to basic call - please upgrade groq] {sdk_error}")
            completion = client.chat.completions.create(
                model=active_model,
                messages=messages,
                response_format={"type": "json_object"}
            )
        content = completion.choices[0].message.content.strip()
        return fix_escaped_whitespace(json.loads(content))

    try:
        try:
            parsed_data = call_groq()
        except Exception as first_error:
            # Reasoning models can still occasionally return a malformed/incomplete
            # payload. One silent retry clears the large majority of these without
            # making the user click the button again themselves.
            print(f"Retrying after transient error: {first_error}")
            parsed_data = call_groq()

        return jsonify(parsed_data)

    except Exception as e:
        print(f"System Error: {e}")
        fallback_data = {
            "macros": {"protein": "N/A", "carbs": "N/A", "fats": "N/A"},
            "menu": {
                "breakfast": "System error processing response.",
                "lunch": "Please try synthesizing again.",
                "dinner": "System error."
            },
            "ingredient_analysis": [],
            "recipes": [
                {
                    "meal": "Error",
                    "title": "AI System Error",
                    "prep_time": "-",
                    "cook_time": "-",
                    "ingredients": [],
                    "steps": [f"The AI encountered an unexpected error: {str(e)}"]
                }
            ],
            "shopping_list": []
        }
        return jsonify(fallback_data)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
import os
import base64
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
    cuisine = request.form.get('cuisine', 'Standard American')
    effort = request.form.get('effort', 'Medium (30 mins)')
    text_ingredients = request.form.get('ingredients', '')
    image_file = request.files.get('pantry_image')
    
    # Extract structural list arrays for manual identification references
    corrected_names = request.form.getlist('corrected_names')
    corrected_files = request.files.getlist('corrected_images')
    
    json_instructions = """
    You must return a raw JSON object string matching this format layout precisely:
    {
      "macros": {
         "protein": "e.g., 140g",
         "carbs": "e.g., 210g",
         "fats": "e.g., 65g"
      },
      "menu": {
         "breakfast": "A single plain text sentence string detailing recipes and structural macro details.",
         "lunch": "A single plain text sentence string detailing recipes and structural macro details.",
         "dinner": "A single plain text sentence string detailing recipes and structural macro details."
      },
      "ingredient_analysis": [
        {
          "name": "Ingredient Name",
          "status": "Good" or "Bad",
          "reasoning": "Nutritional clinical reasoning mapping this item specifically to the current lifestyle persona, health conditions, or cuisine targets."
        }
      ],
      "recipes": "Markdown formatted string containing 2-3 structured meal ideas optimizing the identified good materials and matching the target persona, cuisine style, and effort tolerance limits.",
      "shopping_list": ["ingredient 1", "ingredient 2", "ingredient 3"]
    }
    CRITICAL DIRECTIONS: 
    1. If no ingredients are explicitly supplied in the snapshot, text tags, or specimen training pairs, return an empty array [] for "ingredient_analysis" and directly construct recipes and macro/menu values matching the lifestyle profile parameters completely from scratch.
    2. If ingredients are provided, the recipes section must focus heavily on optimizing and using the verified 'Good' items while avoiding or warning against the 'Bad' ones.
    3. Keep values for breakfast, lunch, and dinner as plain text sentence strings, NOT nested objects.
    """
    
    base_instructions = (
        f"You are NutriCraft AI, an elite sports and medical dietitian. Create a personalized, unified plan "
        f"matching these parameters: Persona={persona}, Cuisine={cuisine}, Effort/Time Constraints={effort}. "
        f"{json_instructions}"
    )
    
    # Build dynamic multi-modal message arrays
    messages_content = []
    
    # Text instructions initialization
    text_payload = f"{base_instructions} Active input item labels provided by user: {text_ingredients if text_ingredients else 'None provided.'}"
    if corrected_names:
        text_payload += " NOTE: The user has attached training specimen pairs below mapping explicit labels directly to physical packaging images. Use these reference pairs to recognize identical or similar items if visible in the environment snapshot."
        
    messages_content.append({"type": "text", "text": text_payload})
    
    use_vision_model = False
    
    # Process primary snapshot image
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

    if use_vision_model:
        active_model = "meta-llama/llama-4-scout-17b-16e-instruct"
        messages = [{"role": "user", "content": messages_content}]
    else:
        payload_text = (
            f"{base_instructions} Active inventory elements provided: "
            f"{text_ingredients if text_ingredients else 'No physical items provided. Create baseline customized recipes and menus completely from scratch matching profile preferences.'}"
        )
        messages = [{"role": "user", "content": payload_text}]
        active_model = "llama-3.1-8b-instant"

    try:
        completion = client.chat.completions.create(
            model=active_model,
            messages=messages,
            response_format={"type": "json_object"}
        )
        return completion.choices[0].message.content
    except Exception as e:
        return jsonify({"error": f"Unified system processing interruption: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
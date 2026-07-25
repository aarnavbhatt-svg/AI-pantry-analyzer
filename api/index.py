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
    cuisine = request.form.get('cuisine', 'Standard American')
    effort = request.form.get('effort', 'Medium (30 mins)')
    text_ingredients = request.form.get('ingredients', '')
    image_file = request.files.get('pantry_image')
    
    # Extract structural list arrays for manual identification references
    corrected_names = request.form.getlist('corrected_names')
    corrected_files = request.files.getlist('corrected_images')
    
    json_instructions = """
    You must respond ONLY with a raw, valid JSON object matching this exact structure:
    {
      "macros": {
         "protein": "140g",
         "carbs": "210g",
         "fats": "65g"
      },
      "menu": {
         "breakfast": "A single plain text sentence.",
         "lunch": "A single plain text sentence.",
         "dinner": "A single plain text sentence."
      },
      "ingredient_analysis": [
        {
          "name": "Ingredient Name",
          "status": "Good",
          "reasoning": "Nutritional reasoning."
        }
      ],
      "recipes": "Markdown formatted string containing 2-3 structured meal ideas.",
      "shopping_list": ["ingredient 1", "ingredient 2"]
    }
    """
    
    base_instructions = (
        f"You are NutriCraft AI. Create a personalized plan "
        f"matching parameters: Persona={persona}, Cuisine={cuisine}, Effort={effort}. "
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
    # Vision Model: qwen/qwen3.6-27b
    # Text Model:   llama-3.3-70b-versatile
    # ---------------------------------------------------------
    if use_vision_model:
        active_model = "qwen/qwen3.6-27b"
        messages = [{"role": "user", "content": messages_content}]
    else:
        payload_text = (
            f"{base_instructions} Active inventory elements provided: "
            f"{text_ingredients if text_ingredients else 'No physical items provided.'}"
        )
        messages = [{"role": "user", "content": payload_text}]
        active_model = "llama-3.3-70b-versatile"

    try:
        completion = client.chat.completions.create(
            model=active_model,
            messages=messages,
            response_format={"type": "json_object"}
        )
        
        content = completion.choices[0].message.content.strip()
        parsed_data = json.loads(content)
        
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
            "recipes": f"⚠️ **AI System Error:** The AI encountered an unexpected error: \n\n`{str(e)}`",
            "shopping_list": []
        }
        return jsonify(fallback_data)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

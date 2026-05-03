import streamlit as st
from groq import Groq
from gtts import gTTS
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
import requests
from io import BytesIO

st.set_page_config(page_title="AI Storyboard Creator", layout="wide")
st.title("🎬 AI Storyboard Creator")

# -------------------------
# API KEYS (Secrets)
# -------------------------
groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])
HF_API_KEY = st.secrets["HF_API_KEY"]

# -------------------------
# INPUT
# -------------------------
prompt = st.text_area("✍️ Enter your story idea")

# -------------------------
# AI SCRIPT (Groq)
# -------------------------
def generate_script(text):
    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": "Create exactly 4 scenes. Each scene should have: Scene Title, Visual Description, Narration."},
            {"role": "user", "content": text}
        ]
    )
    return response.choices[0].message.content

def generate_real_image(prompt):
    API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-2"
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}

    response = requests.post(API_URL, headers=headers, json={"inputs": prompt})

    print(response.status_code)  # DEBUG

    if response.status_code != 200:
        st.error(f"API Error: {response.status_code}")
        return None

    return Image.open(BytesIO(response.content))
# -------------------------
# FALLBACK IMAGE
# -------------------------
def generate_dummy_image(scene, idx):
    img = Image.new("RGB", (512, 512), color=(50*idx % 255, 100, 150))
    d = ImageDraw.Draw(img)
    d.text((20, 250), scene[:40], fill=(255,255,255))
    return img

# -------------------------
# AUDIO
# -------------------------
def generate_audio(text, idx):
    path = f"scene_{idx}.mp3"
    gTTS(text).save(path)
    return path

# -------------------------
# VIDEO
# -------------------------
def create_video(images, audios):
    clips = []
    for img, aud in zip(images, audios):
        img.save(f"temp_{len(clips)}.png")
        clip = ImageClip(f"temp_{len(clips)}.png").set_duration(4)
        audio = AudioFileClip(aud)
        clip = clip.set_audio(audio)
        clips.append(clip)

    final = concatenate_videoclips(clips)
    final.write_videofile("final.mp4", fps=24)
    return "final.mp4"

# -------------------------
# MAIN BUTTON
# -------------------------
if st.button("🚀 Generate Storyboard"):

    with st.spinner("Generating script..."):
        script = generate_script(prompt)

    st.subheader("📜 Script")
    st.write(script)

    scenes = script.split("\n")

    images = []
    audios = []

    for i, scene in enumerate(scenes[:4]):

        col1, col2 = st.columns(2)

        with col1:
            img = generate_real_image(scene)

            if img is None:
                img = generate_dummy_image(scene, i)

            st.image(img)
            images.append(img)

        with col2:
            st.write(scene)
            audio = generate_audio(scene, i)
            st.audio(audio)
            audios.append(audio)

    st.subheader("🎬 Final Video")

    video = create_video(images, audios)

    st.video(video)

    with open(video, "rb") as f:
        st.download_button("⬇️ Download Video", f)

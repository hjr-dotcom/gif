import os
# --- CORREÇÃO DO ERRO ANTIALIAS ---
import PIL.Image
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS
# ----------------------------------

from flask import Flask, render_template, request, send_from_directory
import yt_dlp
from moviepy.editor import VideoFileClip

app = Flask(__name__)

# Configurações
DOWNLOAD_FOLDER = 'downloads'
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

def baixar_e_criar_sticker(url):
    # Limpa a pasta antes de começar (para não acumular lixo)
    for f in os.listdir(DOWNLOAD_FOLDER):
        os.remove(os.path.join(DOWNLOAD_FOLDER, f))

    ydl_opts = {
        'outtmpl': os.path.join(DOWNLOAD_FOLDER, 'video_original.%(ext)s'),
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'quiet': True,
        'noplaylist': True
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_path = ydl.prepare_filename(info)
    except Exception as e:
        return None, f"Erro ao baixar: {str(e)}"

    output_filename = 'sticker.webp'
    output_path = os.path.join(DOWNLOAD_FOLDER, output_filename)
    
    try:
        clip = VideoFileClip(video_path)
        duracao = min(clip.duration, 5) 
        clip = clip.subclip(0, duracao)
        
        # --- LÓGICA DE CORTE INTELIGENTE (512x512) ---
        w, h = clip.size
        if w > h:
            clip = clip.resize(height=512)
            clip = clip.crop(x1=clip.w/2 - 256, y1=0, width=512, height=512)
        else:
            clip = clip.resize(width=512)
            clip = clip.crop(x1=0, y1=clip.h/2 - 256, width=512, height=512)
        # ---------------------------------------------

        clip.write_videofile(output_path, codec='libwebp', audio=False, logger=None, preset='default', fps=15)
        clip.close()
        
        if os.path.exists(video_path):
            os.remove(video_path)
        
        return output_filename, None
    except Exception as e:
        return None, f"Erro ao processar: {str(e)}"

@app.route('/', methods=['GET', 'POST'])
def home():
    sticker_pronto = None
    erro = None

    if request.method == 'POST':
        url = request.form.get('prompt')
        nome_arquivo, erro = baixar_e_criar_sticker(url)
        
        if nome_arquivo:
            sticker_pronto = nome_arquivo

    return render_template('index.html', sticker=sticker_pronto, erro=erro)

# Rota especial para o site conseguir "ler" a imagem da pasta downloads
@app.route('/baixar/<filename>')
def download_file(filename):
    return send_from_directory(DOWNLOAD_FOLDER, filename)

if __name__ == '__main__':
    app.run(debug=True)
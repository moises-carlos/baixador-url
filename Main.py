from flask import Flask, render_template, request, jsonify, send_file
import yt_dlp
import os
import json
import threading
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)

DOWNLOAD_FOLDER = os.path.abspath("downloads")
HISTORY_FILE = "history.json"
history_lock = threading.Lock() # Trava para evitar erros no arquivo

os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

progress_data = {}

def load_history():
    with history_lock:
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except:
            return []

def save_history(data):
    with history_lock:
        with open(HISTORY_FILE, "w") as f:
            json.dump(data, f, indent=2)

def download_video(task_id, url, quality):
    def hook(d):
        if d["status"] == "downloading":
            # Extrair apenas números da string de progresso
            p = d.get("_percent_str", "0%").replace("%", "").strip()
            try:
                progress_data[task_id]["progress"] = float(p)
            except:
                pass
        elif d["status"] == "finished":
            progress_data[task_id]["progress"] = 100

    ydl_opts = {
        "outtmpl": f"{DOWNLOAD_FOLDER}/%(title)s.%(ext)s",
        "format": quality,
        "merge_output_format": "mp4",
        "restrictfilenames": True,
        "noplaylist": True,
        "progress_hooks": [hook],
        "quiet": True
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            # Ajuste de extensão após merge do ffmpeg
            if not os.path.exists(filename):
                for ext in ["mp4", "webm", "mkv"]:
                    alt = os.path.splitext(filename)[0] + "." + ext
                    if os.path.exists(alt):
                        filename = alt
                        break

            history = load_history()
            history.append({
                "title": info.get("title"),
                "file": os.path.basename(filename) # Salvar apenas o nome do arquivo
            })
            save_history(history)

            progress_data[task_id]["status"] = "done"
            progress_data[task_id]["file"] = os.path.basename(filename)
    except Exception as e:
        print(f"Erro no download: {e}")
        progress_data[task_id]["status"] = "error"

@app.route("/")
def index():
    history = load_history()
    return render_template("index.html", history=history)

@app.route("/start", methods=["POST"])
def start_download():
    data = request.get_json() # Mudar para JSON para facilitar
    url = data.get("url")
    quality = data.get("quality", "best")

    if not url:
        return jsonify({"error": "URL vazia"}), 400

    task_id = str(uuid.uuid4())
    progress_data[task_id] = {"progress": 0, "status": "downloading", "file": None}

    threading.Thread(target=download_video, args=(task_id, url, quality)).start()
    return jsonify({"task_id": task_id})

@app.route("/progress/<task_id>")
def progress(task_id):
    return jsonify(progress_data.get(task_id, {"progress": 0, "status": "not_found"}))

@app.route("/download")
def download_file():
    filename = request.args.get("file")
    if not filename:
        return "Arquivo não especificado", 400
    
    # Segurança: impede que acessem pastas fora do downloads/
    return send_from_directory(DOWNLOAD_FOLDER, secure_filename(filename), as_attachment=True)

if __name__ == "__main__":
    from flask import send_from_directory
    app.run(debug=True)
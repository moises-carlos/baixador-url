# Use uma imagem leve do Python
FROM python:3.10-slim

# Instala o ffmpeg (necessário para o yt-dlp unir vídeo e áudio)
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Define o diretório de trabalho
WORKDIR /app

# Copia e instala as dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código
COPY . .

# Cria a pasta de downloads (garantindo permissões)
RUN mkdir -p downloads && chmod 777 downloads

# Comando para rodar o app com Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:10000", "Main:app"]

# Language Desk

Language Desk is a browser-based translation tool for supported pairs across nine languages. It uses Apertium with MyMemory as a fallback.

## Run locally

With Python 3 installed, open a terminal in this folder and run:

```powershell
python app.py
```

Open http://127.0.0.1:3001/ in your browser. The app uses Python's standard library and needs an internet connection to reach the translation services.

Choose a source and target language, enter up to 1,000 characters, and select **Translate**. You can try a sample, copy the result, or swap the languages when the reverse direction is available. The server sends the source text to Apertium and uses MyMemory if Apertium fails. MyMemory's anonymous quota is shared by requests from your IP address.

## Run with Docker

With Docker running in Linux container mode, build and start the image from this folder.

```powershell
docker build -t language-desk .
docker run -d --name language-desk -p 127.0.0.1:3003:3001 language-desk
```

Open http://127.0.0.1:3003/ in your browser. In the port mapping, `3003` is the port on your computer and `3001` is the port inside the container. If port 3003 is in use, change the host port and open the matching URL.

Run `docker stop language-desk` to stop the container and `docker start language-desk` to start the existing container again.

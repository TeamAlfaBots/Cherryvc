# 🍒 cherryVc

Personal group ke liye VC keeper bot. 5 Pyrogram session ID group join karke VC mein
active rehte hain taaki VC hamesha ON rahe. Spam ya misuse ke liye nahi hai.

## Commands
| Command | Kaam |
|---|---|
| `/start` | Intro + inline menu |
| `/join <link>` | 5 sessions group join |
| `/joinvc <link/chat id>` | 5 sessions VC join |
| `/autotrigger <link/chat id>` | Group mein VC on hote hi 5 sessions auto join (sessions pehle se member hon) |
| `/untrigger <link/chat id>` | Auto trigger band |
| `/leave <link/chat id>` | 5 sessions group leave |
| `/vcleave <link/chat id>` | 5 sessions VC leave |
| `/active` | Active sessions |
| `/adsudo`, `/rmsudo` | Sudo add/remove (owner only) |

## Setup
1. `API_ID` / `API_HASH` -> https://my.telegram.org
2. `BOT_TOKEN` -> @BotFather
3. `sample.env` ko `.env` naam se copy karke values bharo
4. 5 string sessions banao (apne hi accounts ke):

```python
from pyrogram import Client
with Client("gen", api_id=API_ID, api_hash="API_HASH", in_memory=True) as app:
    print(app.export_session_string())
```
5. Run: `pip install -r requirements.txt && python main.py` (ffmpeg install hona chahiye)
6. Docker: `docker build -t cherryvc . && docker run --env-file .env cherryvc`
7. Render: repo push karo -> New -> Blueprint -> `render.yaml`

## Notes
- VC pehle se ON hona chahiye, aur sessions group ke member hone chahiye.
- Chat id se `/joinvc` tabhi chalega jab session pehle se group mein ho.
- `/autotrigger` list `watch.json` mein save hoti hai.
- `sudo.json` Render par redeploy mein reset hoga (disk attach karo ya DB use karo).

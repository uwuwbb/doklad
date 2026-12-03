import asyncio, io
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
import config as c

def _svc():
    creds = Credentials(None, refresh_token=c.GOOGLE_REFRESH_TOKEN, client_id=c.GOOGLE_CLIENT_ID,
                        client_secret=c.GOOGLE_CLIENT_SECRET, token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/drive"])
    return build("drive", "v3", credentials=creds, cache_discovery=False)

FIELDS = "id,name,mimeType,size,createdTime,parents,appProperties"

def _shape(f):
    p = f.get("appProperties") or {}
    return {"id": f["id"], "name": f["name"], "mime": f.get("mimeType"), "size": int(f.get("size", 0)),
            "date": p.get("date", f["createdTime"][:10]), "patient": p.get("patient", ""),
            "disease": p.get("disease", ""), "note": p.get("note", ""), "created": f["createdTime"]}

def _upload(name, data, mime, props):
    media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mime or "application/octet-stream", resumable=False)
    meta = {"name": name, "parents": [c.DRIVE_FOLDER_ID], "appProperties": props}
    return _svc().files().create(body=meta, media_body=media, fields=FIELDS).execute()

def _list():
    s, out, token = _svc(), [], None
    while True:
        r = s.files().list(q=f"'{c.DRIVE_FOLDER_ID}' in parents and trashed=false",
                           fields=f"nextPageToken,files({FIELDS})", pageSize=200,
                           orderBy="createdTime desc", pageToken=token).execute()
        out += r["files"]; token = r.get("nextPageToken")
        if not token or len(out) >= 2000: return out

def _get(fid):
    f = _svc().files().get(fileId=fid, fields=FIELDS).execute()
    if c.DRIVE_FOLDER_ID not in (f.get("parents") or []): return None  # faqat shu papkadagi fayllar
    return f

def _download(fid): return _svc().files().get_media(fileId=fid).execute()

async def upload(name, data, mime, props): return _shape(await asyncio.to_thread(_upload, name, data, mime, props))
async def list_files(): return [_shape(f) for f in await asyncio.to_thread(_list)]
async def get_file(fid):
    f = await asyncio.to_thread(_get, fid); return _shape(f) if f else None
async def download(fid): return await asyncio.to_thread(_download, fid)

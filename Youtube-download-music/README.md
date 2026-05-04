# YouTube Download Music

Tool Python de tai audio tu video, playlist, hoac kenh YouTube va luu thanh MP3.
Co san GUI de bam chon de dung va CLI de chay nhanh bang lenh.

## Yeu Cau

- Python 3.12+ hoac Python 3.x tuong thich
- ffmpeg da cai va co trong `PATH`
- Python package trong `requirements.txt`

Kiem tra nhanh:

```powershell
py -3 --version
ffmpeg -version
```

Cai dependency:

```powershell
py -3 -m pip install -r requirements.txt
```

Neu gap loi YouTube 403/Forbidden, update `yt-dlp` truoc:

```powershell
py -3 -m pip install -U yt-dlp
```

## Cach Dung

Mo giao dien:

```powershell
py -3 app.py
```

## Dong Goi Portable Cho Windows

Tren may build, can co Python va ffmpeg trong `PATH`, sau do chay:

```powershell
.\build_portable.ps1
```

Hoac bam:

```powershell
build_portable.bat
```

Goi portable se nam o:

```text
release\YouTubeDownloadMusic\
```

Copy ca thu muc `YouTubeDownloadMusic` do sang may khac va chay `Start GUI.bat`.
May nhan khong can cai Python, `yt-dlp`, hay ffmpeg rieng vi da duoc dong goi kem.

Tai audio tu video:

```powershell
py -3 main.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Tai audio tu kenh:

```powershell
py -3 main.py "https://www.youtube.com/@channel"
```

Tai thu 2 video dau tien cua kenh hoac playlist:

```powershell
py -3 main.py "https://www.youtube.com/@channel" --limit 2
```

Mac dinh file MP3 duoc luu vao `downloads/` voi chat luong `320k`.

## Tuy Chon

```text
--output DIR          Doi thu muc luu file, mac dinh downloads
--quality 128|192|256|320
                      Doi bitrate MP3, mac dinh 320
--limit N             Gioi han so video khi tai playlist/kenh
--yes-playlist        Tai playlist/kenh, da la mac dinh
--no-archive          Khong dung download_archive.txt de bo qua file da tai
```

## Ghi Chu

- `download_archive.txt` nam trong thu muc output va giup lan sau khong tai trung video da tai.
- Tool chi danh cho noi dung YouTube cong khai hoac noi dung ban co quyen tai.
- Tool khong duoc thiet ke de vuot DRM, paywall, hoac private access.

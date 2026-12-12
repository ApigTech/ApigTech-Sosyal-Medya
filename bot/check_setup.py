"""Meta erişim anahtarını paylaşım yapmadan kontrol eder.

Anahtar ortam değişkeninden okunur ve hiçbir zaman ekrana yazdırılmaz.
Çıktıda, GitHub'a IG_USER_ID olarak girilecek Instagram hesap kimliği görünür.

PowerShell'de kullanım (anahtar komut geçmişine yazılmasın diye gizli sorulur):
    $s = Read-Host "Anahtar" -AsSecureString
    $env:IG_ACCESS_TOKEN = [System.Net.NetworkCredential]::new("", $s).Password
    python bot/check_setup.py
    Remove-Item Env:IG_ACCESS_TOKEN
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

REQUIRED_PERMISSIONS = {
    "instagram_basic",
    "instagram_content_publish",
    "pages_show_list",
    "pages_read_engagement",
}


def get(path: str, token: str, host: str, version: str, fields: str | None = None) -> dict:
    params = {"access_token": token}
    if fields:
        params["fields"] = fields
    url = f"https://{host}/{version}/{path}?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            message = json.loads(body).get("error", {}).get("message", body)
        except json.JSONDecodeError:
            message = body
        raise RuntimeError(f"Graph API hatası ({error.code}): {message}") from None


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("IG_ACCESS_TOKEN ortam değişkeni boş. Kullanım için dosyanın başındaki açıklamaya bakın.")
        return 1

    host = os.environ.get("GRAPH_HOST", "graph.facebook.com")
    version = os.environ.get("GRAPH_API_VERSION", "v23.0")
    ok = True

    try:
        me = get("me", token, host, version, "id,name")
        print(f"Anahtar geçerli. Sahibi: {me.get('name', '?')}")

        granted = {
            item["permission"]
            for item in get("me/permissions", token, host, version).get("data", [])
            if item.get("status") == "granted"
        }
        missing = sorted(REQUIRED_PERMISSIONS - granted)
        if missing:
            ok = False
            print(f"EKSİK İZİNLER: {', '.join(missing)}")
        else:
            print("Gerekli izinlerin hepsi var.")

        pages = get(
            "me/accounts", token, host, version,
            "name,instagram_business_account{id,username}",
        ).get("data", [])
        if not pages:
            ok = False
            print("Bu anahtarla erişilebilen Facebook sayfası yok. Sayfayı System User'a atadığınızdan emin olun.")
        for page in pages:
            ig = page.get("instagram_business_account")
            if ig:
                print(f"Sayfa: {page.get('name')} → Instagram: @{ig.get('username')}")
                print(f"  IG_USER_ID = {ig.get('id')}")
            else:
                print(f"Sayfa: {page.get('name')} → bağlı Instagram hesabı yok.")
    except RuntimeError as error:
        print(f"HATA: {error}")
        return 1

    if ok:
        print("Kurulum tamam görünüyor. IG_USER_ID değerini GitHub Secrets'a ekleyebilirsiniz.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

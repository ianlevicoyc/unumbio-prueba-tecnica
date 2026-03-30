import asyncio
import os
import httpx
import urllib.parse
from playwright.async_api import async_playwright

class CamboyaScraper:
    def __init__(self):
        self.base_url = "https://digitalip.cambodiaip.gov.kh"
        self.api_url = f"{self.base_url}/api/v1/web/trademark-search"
        self.output_dir = os.path.join("output", "images")
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)
            
        self.session_cookies = ""
        self.xsrf_token = ""

    async def get_auth_context(self):
        print("[*] Iniciando navegador para capturar sesión y tokens...")
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            
            try:
                await page.goto(f"{self.base_url}/en/trademark-search", wait_until="networkidle", timeout=60000)
                await asyncio.sleep(8) 
                
                cookies = await context.cookies()
                cookie_dict = {c['name']: c['value'] for c in cookies}
                self.session_cookies = "; ".join([f"{k}={v}" for k, v in cookie_dict.items()])
                
                raw_token = cookie_dict.get("XSRF-TOKEN", "")
                self.xsrf_token = urllib.parse.unquote(raw_token)
                
                if self.session_cookies and self.xsrf_token:
                    print("[+] Sesión y Token CSRF capturados con éxito.")
            except Exception as e:
                print(f"[!] Error de conexión: {e}")
            finally:
                await browser.close()

    async def download_mark(self, filing_number):
        if not self.session_cookies:
            return

        # Headers para la API de búsqueda
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Cookie": self.session_cookies,
            "Origin": self.base_url,
            "Referer": f"{self.base_url}/en/trademark-search",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "X-Requested-With": "XMLHttpRequest",
            "X-XSRF-TOKEN": self.xsrf_token
        }
        
        payload = {
            "page": 1, "perPage": 20, "search": filing_number,
            "filter": { "province": [], "country": [], "status": [], "applicationType": [], "markFeature": [], "classification": [], "date": [], "fillDate": [], "regisDate": [], "receptionDate": [] },
            "advanceSearch": [{"type": "all", "strategy": "contains_word", "selectedValues": [], "inputValue": "", "connectingOperator": "OR"}],
            "isAdvanceSearch": False, "dateOption": "", "typeSubmit": "filter"
        }
        
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            try:
                # 1. Obtenemos los datos de la marca
                resp = await client.post(self.api_url, json=payload, headers=headers)
                
                if resp.status_code == 200:
                    json_data = resp.json()
                    results = []
                    if "data" in json_data and "data" in json_data["data"]:
                        results = json_data["data"]["data"]
                    elif "data" in json_data:
                        results = json_data["data"]
                    
                    if results:
                        tm = results[0]
                        tm_id = tm.get("id") or tm.get("_id")
                        
                        # 2. Descargamos la imagen usando la URL secreta que descubriste
                        img_url = f"{self.base_url}/trademark-logo/{tm_id}?type=ts_logo_thumbnail"
                        
                        # Para la imagen, a veces no se necesita tanto header de seguridad
                        img_headers = {"Cookie": self.session_cookies, "User-Agent": headers["User-Agent"], "Referer": headers["Referer"]}
                        img_resp = await client.get(img_url, headers=img_headers)
                        
                        if img_resp.status_code == 200:
                            filename = f"{filing_number.replace('/', '_')}.jpg"
                            with open(os.path.join(self.output_dir, filename), "wb") as f:
                                f.write(img_resp.content)
                            print(f"[OK] Imagen guardada: {filing_number}")
                        else:
                            print(f"[!] Error descargando imagen ({img_resp.status_code})")
                    else:
                        print(f"[?] Búsqueda sin resultados para {filing_number}")
                else:
                    print(f"[!] Error API {resp.status_code} para {filing_number}")
            except Exception as e:
                print(f"[!] Fallo técnico: {e}")

async def main():
    numbers = ["KH/49633/12", "KH/59286/14", "KH/83015/18"]
    scraper = CamboyaScraper()
    await scraper.get_auth_context()
    
    for n in numbers:
        await scraper.download_mark(n)
        await asyncio.sleep(2) 

    print("\n[***] Tarea finalizada. Revisa la carpeta output/images")

if __name__ == "__main__":
    asyncio.run(main())
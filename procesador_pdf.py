import json
import os

class PDFProcessor:
    def __init__(self, input_file):
        self.input_file = input_file
        with open(input_file, 'r', encoding='utf-8') as f:
            self.pages = json.load(f)

    def extract_b1_records(self):
        all_records = []
        is_in_b1 = False

        for page in self.pages:
            page_num = page['page']
            blocks = page.get('textboxhorizontal', [])
            
            # Ordenar bloques por posición vertical (top) para leer en orden
            blocks.sort(key=lambda x: x['top'])

            current_record = {}
            
            for block in blocks:
                text = block['text'].strip()

                # Detectar inicio y fin de sección
                if "PART B" in text: continue
                if "B.1." in text:
                    is_in_b1 = True
                    continue
                if is_in_b1 and ("B.2." in text or "PART C" in text):
                    is_in_b1 = False
                    break

                if is_in_b1:
                    # Lógica de extracción por códigos INID
                    if text.startswith("210"):
                        if current_record: all_records.append(current_record)
                        current_record = {"_PAGE": page_num, "210": text.replace("210", "").strip()}
                    elif text.startswith("111") and current_record is not None:
                        current_record["111"] = text.replace("111", "").strip()
                    elif text.startswith("151") and current_record is not None:
                        current_record["151"] = text.replace("151", "").strip()
                    elif text.startswith("450") and current_record is not None:
                        current_record["450"] = text.replace("450", "").strip()
                    elif text.startswith("400") and current_record is not None:
                        # El campo 400 suele ser una lista
                        val = text.replace("400", "").strip()
                        current_record["400"] = [val] if val else []

            if current_record and current_record not in all_records:
                all_records.append(current_record)

        return {"B": {"1": all_records}}

    def save_output(self, data, output_name):
        os.makedirs("output", exist_ok=True)
        with open(f"output/{output_name}", 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[OK] Archivo {output_name} generado en carpeta output/")

if __name__ == "__main__":
    # Asegúrate de tener el archivo JSON en la misma carpeta
    processor = PDFProcessor("BUL_EM_TM_2024000007_001.json")
    data = processor.extract_b1_records()
    processor.save_output(data, "BUL_EM_TM_2024000007_002.json")
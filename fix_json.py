import os, json  
def fix_jsons(root_dir):  
    for dirpath, dirnames, filenames in os.walk(root_dir):  
        dirnames[:] = [d for d in dirnames if not d.startswith('.') and d not in ['__pycache__', 'venv', '.venv', 'streamlit_env', '.python-user', '.python-libs']]  
        for filename in filenames:  
            if filename.endswith('.json'):  
                filepath = os.path.join(dirpath, filename)  
                try:  
                    with open(filepath, 'r', encoding='utf-8-sig') as f: content = f.read().strip()  
                    if not content: continue  
                    try: json.loads(content)  
                    except json.JSONDecodeError:  
                        decoder = json.JSONDecoder()  
                        try:  
                            valid_obj, _ = decoder.raw_decode(content)  
                            with open(filepath, 'w', encoding='utf-8') as fw: json.dump(valid_obj, fw, indent=4, ensure_ascii=False)  
                            print(f'? Duzeltildi: {filepath}')  
                        except:  
                            with open(filepath, 'w', encoding='utf-8') as fw: json.dump({}, fw, indent=4, ensure_ascii=False)  
                except: pass  
print('--- JSON Mutabakat Taramasi Tamamlandi ---')  
fix_jsons(r'C:\Users\Habitat\Desktop\trm-ekosistem-ticari-kuresel-otomasyon') 

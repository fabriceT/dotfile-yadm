#!/usr/bin/env python3
"""
rizin_ollama_analyzer.py
Analyse de code : Rizin (désassemblage) → Ollama (ornith-1.5)
Dépendances : pip install rzpipe requests
"""
import json
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime
import requests
import rzpipe
# =============================================================
# CONFIGURATION
# =============================================================
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "ornith-1.5"
OLLAMA_TIMEOUT = 120 # secondes
SYSTEM_PROMPT = """Tu es un expert en ingenierie inverse et en analyse de code bas-niveau.
Tu recois du code desassemble (x86/x64 ou autre architecture) et tu dois :
1. Identifier le role de la fonction
2. Decrire son algorithme en pseudo-code clair
3. Signaler les patterns interessants (crypto, obfuscation, syscalls, etc.)
4. Proposer un nom de fonction pertinent
5. Signaler les vulnerabilites potentielles (buffer overflow, integer overflow, etc.)
Reponds en francais, de maniere structuree et concise."""
USER_PROMPT_TEMPLATE = """Analyse la fonction desassemblee suivante :
**Nom actuel :** {func_name}
**Adresse :** {func_addr}
**Taille :** {func_size} bytes
**Architecture :** {arch}
```asm
{disassembly}
```
Fournis ton analyse structuree."""
# =============================================================
# OLLAMA CLIENT
# =============================================================
class OllamaClient:
def __init__(self, host: str, model: str, timeout: int = 120):
self.host = host
self.model = model
self.timeout = timeout
self._check_connection()
def _check_connection(self):
try:
r = requests.get(f"{self.host}/api/tags", timeout=5)
r.raise_for_status()
models = [m["name"] for m in r.json().get("models", [])]
if self.model not in models and f"{self.model}:latest" not in models:
print(f"[!] Modele '{self.model}' non trouve. Disponibles : {models}")
print(f" Lancez : ollama pull {self.model}")
sys.exit(1)
except requests.ConnectionError:
print(f"[!] Impossible de joindre Ollama sur {self.host}")
print(" Verifiez que 'ollama serve' tourne.")
sys.exit(1)
def analyze(self, prompt: str) -> str:
payload = {
"model": self.model,
"prompt": prompt,
"system": SYSTEM_PROMPT,CommenterSurligner
"stream": False,
"options": {
"temperature": 0.2,
"num_ctx": 8192,
"num_predict": 2048
}
}
try:
r = requests.post(
f"{self.host}/api/generate",
json=payload,
timeout=self.timeout
)
r.raise_for_status()
return r.json().get("response", "").strip()
except requests.Timeout:
return "[!] Timeout - la reponse a pris trop de temps."
except requests.RequestException as e:
return f"[!] Erreur API : {e}"
# =============================================================
# RIZIN ANALYZER
# =============================================================
class RizinAnalyzer:
def __init__(self, binary_path: str):
self.binary_path = binary_path
self.rz = rzpipe.open(binary_path)
self.arch = "inconnue"
def setup(self, full_analysis: bool = True):
"""Configure Rizin et lance l'analyse."""
self.rz.cmd("e asm.syntax=intel")
self.rz.cmd("e asm.bytes=false")
self.rz.cmd("e asm.comments=true")
info = self.rz.cmdj("ij") or {}
bin_info = info.get("core", {}).get("bin", [{}])
if bin_info:
self.arch = bin_info[0].get("arch", "inconnue")
if full_analysis:
print("[*] Analyse en cours (aa)...")
self.rz.cmd("aa")
self.rz.cmd("aar")
print("[+] Analyse terminee.")
def get_functions(self) -> list:
"""Retourne la liste des fonctions analysees."""
funcs = self.rz.cmdj("aflj")
return funcs if funcs else []
def disassemble_function(self, addr: int) -> str:
"""Desassemble une fonction a l'adresse donnee."""
result = self.rz.cmd(f"pdf @ {addr}")
return result.strip() if result else ""
def close(self):
self.rz.quit()
# =============================================================
# ORCHESTRATEUR
# =============================================================
def run_analysis(
binary: str,
output_file: str = None,
max_functions: int = None,
min_size: int = 0,
filter_pattern: str = None,
delay: float = 0.0
):
# Initialisation
print(f"\n{'=' * 60}")
print(f" RIZIN -> OLLAMA ANALYZER")
print(f" Binaire : {binary}")
print(f" Modele : {OLLAMA_MODEL}")
print(f"{'=' * 60}\n")
analyzer = RizinAnalyzer(binary)
analyzer.setup(full_analysis=True)
ollama = OllamaClient(OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_TIMEOUT)
# Recuperation des fonctions
functions = analyzer.get_functions()
print(f"[*] {len(functions)} fonctions trouvees.\n")
# Filtres
if min_size > 0:
functions = [f for f in functions if f.get("size", 0) >= min_size]
print(f" -> {len(functions)} apres filtre taille >= {min_size} bytes")
if filter_pattern:
functions = [f for f in functions if filter_pattern in f.get("name", "")]
print(f" -> {len(functions)} apres filtre nom contenant '{filter_pattern}'")
if max_functions:
functions = functions[:max_functions]
print(f" -> {len(functions)} premieres fonctions (limite : {max_functions})")
# Preparation de la sortie
output_lines = []
output_lines.append(f"# Analyse de {Path(binary).name}")
output_lines.append(f"# Date : {datetime.now().isoformat()}")
output_lines.append(f"# Modele : {OLLAMA_MODEL}")
output_lines.append(f"# Fonctions analysees : {len(functions)}\n")
# Boucle principale
total = len(functions)
for i, func in enumerate(functions, 1):
name = func.get("name", f"func_{i}")
addr = func.get("offset", 0)
size = func.get("size", 0)
# Skip les fonctions trop courtes (stubs, PLT)
if size < 8:
continue
print(f"[{i}/{total}] {name} @ 0x{addr:x} ({size} bytes)")
# Desassemblage
disasm = analyzer.disassemble_function(addr)
if not disasm:
print(f" [!] Desassemblage vide, skip.")
continue
# Construction du prompt
prompt = USER_PROMPT_TEMPLATE.format(
func_name=name,
func_addr=f"0x{addr:x}",
func_size=size,
arch=analyzer.arch,
disassembly=disasm
)
# Appel Ollama
print(f" [*] Analyse en cours...", end="", flush=True)
start = time.time()
result = ollama.analyze(prompt)
elapsed = time.time() - start
print(f" OK ({elapsed:.1f}s)")
# Stockage du resultat
block = f"\n{'-' * 60}\n"
block += f"## {name} @ 0x{addr:x}\n"
block += f"**Taille :** {size} bytes | **Temps :** {elapsed:.1f}s\n\n"
block += f"### Desassemblage\n```asm\n{disasm}\n```\n\n"
block += f"### Analyse\n{result}\n"
output_lines.append(block)
# Affichage terminal (extrait)
preview = result[:200].replace("\n", " ")
print(f" [>] {preview}...")
# Pause optionnelle (rate limiting)
if delay > 0 and i < total:
time.sleep(delay)
analyzer.close()
# Ecriture du rapport
report = "\n".join(output_lines)
if output_file:
Path(output_file).write_text(report, encoding="utf-8")
print(f"\n[+] Rapport sauvegarde : {output_file}")
else:
print(report)
print(f"\n{'=' * 60}")
print(f" TERMINE - {total} fonctions analysees.")
print(f"{'=' * 60}\n")
# =============================================================
# CLI
# =============================================================
def main():
parser = argparse.ArgumentParser(
description="Analyse de code : Rizin -> Ollama (ornith-1.5)"
)
parser.add_argument("binary", help="Chemin du binaire a analyser")
parser.add_argument(
"-o", "--output",
default=None,
help="Fichier de sortie (Markdown). Defaut : stdout"
)
parser.add_argument(
"-n", "--max-functions",
type=int, default=None,
help="Limiter le nombre de fonctions analysees"
)
parser.add_argument(
"-s", "--min-size",
type=int, default=0,
help="Taille minimale de fonction en bytes (skip les stubs)"
)
parser.add_argument(
"-f", "--filter",
default=None,
help="Filtrer par nom de fonction (sous-chaine)"
)
parser.add_argument(
"-d", "--delay",
type=float, default=0.0,
help="Delai entre chaque appel (secondes)"
)
args = parser.parse_args()
if not Path(args.binary).exists():
print(f"[!] Fichier introuvable : {args.binary}")
sys.exit(1)
run_analysis(
binary=args.binary,
output_file=args.output,
max_functions=args.max_functions,
min_size=args.min_size,
filter_pattern=args.filter,
delay=args.delay
)
if __name__ == "__main__":
main()

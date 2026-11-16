import os
from dotenv import load_dotenv

load_dotenv(override=True)

chave = os.getenv("OPENAI_API_KEY")

if not chave:
    print("ERRO: O arquivo .env não foi encontrado ou está vazio")
else:
    print(f"Chave carregada: {chave[:15]}...{chave[-4:]}")
    print(f"Tamanho: {len(chave)} caracteres")
    print("Se o tamanho for menor que 100, você copiou cortada")
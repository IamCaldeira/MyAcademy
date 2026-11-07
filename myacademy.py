"""MyAcademy - lista os cursos de uma pasta.
Como rodar:  python myacademy.py
"""
import os

pasta = input("Digite o caminho da pasta dos seus cursos (ex.: D:\\Cursos): ").strip().strip('"')

if not os.path.isdir(pasta):
    print("Essa pasta não existe.")
else:
    print()
    print("Seus cursos:")
    cursos = sorted(os.listdir(pasta))
    for nome in cursos:
        if os.path.isdir(os.path.join(pasta, nome)):
            print(" -", nome)

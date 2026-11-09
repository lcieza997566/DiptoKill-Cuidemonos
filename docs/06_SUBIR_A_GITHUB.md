# Subir el proyecto a GitHub (cuenta lcieza997566)

Desde la carpeta `diptokill-cuidemonos`, en PowerShell:

    git init -b main
    git add .
    git status                      (revisá que NO aparezca ningún archivo .env ni .db)
    git commit -m "Primera versión: backend, app Android y documentación"

Con GitHub CLI (`gh auth login` una vez):

    gh repo create lcieza997566/diptokill-cuidemonos --private --source=. --push

Sin GitHub CLI: crear el repositorio **privado** `diptokill-cuidemonos` en github.com y luego:

    git remote add origin https://github.com/lcieza997566/diptokill-cuidemonos.git
    git push -u origin main

Reglas: nunca subir `.env`, claves ni tokens (el `.gitignore` ya los excluye); si algo sensible se subió por error, cambiar la clave de inmediato.

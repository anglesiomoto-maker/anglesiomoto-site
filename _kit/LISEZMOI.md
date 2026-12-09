# Outils de mise à jour du site (ne sont pas publiés : /_kit renvoie 404)

Procédure (dans une session cloud, dépôt cloné dans /home/claude/anglesiomoto-site) :

1. Installer les outils aux chemins attendus :
   cp -r _kit/site4 _kit/build _kit/tr.py _kit/gen.py _kit/fix_lang.py /home/claude/
   mkdir -p /home/claude/export && cp -r img /home/claude/export/img
2. Modifier /home/claude/site4/project/Main.dc.html (FR) : dans renderVals(),
   `motos: [...]` = motos en vente (nom, annee, km, cyl, texte, prix, url, lien, img '/_blob/<id>', sansImg),
   `vendues: [...]` = cartes des motos vendues, `autres` = liste de noms.
   Nouvelle image : l'enregistrer dans /home/claude/export/img/<id>.jpg et utiliser img: '/_blob/<id>'.
   Toute nouvelle phrase FR doit être ajoutée dans tr.py (en, it, es).
3. cd /home/claude/site4/project && python3 /home/claude/gen.py && python3 /home/claude/fix_lang.py
4. python3 /home/claude/build/render.py   -> /home/claude/export
5. Recopier dans le dépôt : export/* à la racine, et site4/project/*.dc.html + tr.py dans _kit/.
6. Créer une branche, committer, pousser, ouvrir une Pull Request. Netlify fabrique un aperçu (Deploy Preview).
   Le site en ligne ne change qu'une fois la Pull Request fusionnée (merge) dans main.

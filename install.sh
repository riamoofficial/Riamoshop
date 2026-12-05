#!/data/data/com.termux/files/usr/bin/bash
SRC="$(cd "$(dirname "$0")" && pwd)"
cd ~/riamoshop || { echo "Dossier riamoshop introuvable"; exit 1; }
for f in affiliation.js amazon.html affiliation.html _headers robots.txt sitemap.xml; do cp "$SRC/$f" .; done
for f in amazon.json mentions-legales.html confidentialite.html cgv.html; do [ -f "$f" ] || cp "$SRC/$f" .; done
read -p "Ton identifiant partenaire Amazon (ex : riamo01-21) : " ID
if echo "$ID" | grep -Eq '^[A-Za-z0-9]+-[0-9]{2}$'; then
  sed -i "s/riamo01-XX/$ID/" affiliation.js; echo "ID enregistré : $ID"
else
  echo "ID invalide : relance le script"; exit 1
fi
grep -q 'affiliation.js' index.html || sed -i 's|</body>|<script src="affiliation.js" defer></script></body>|' index.html
git add index.html affiliation.js amazon.html amazon.json affiliation.html mentions-legales.html confidentialite.html cgv.html _headers robots.txt sitemap.xml
git commit -m "Affiliation Amazon, pages légales, sécurité"
git pull --rebase
git push
echo; echo "À COMPLÉTER avant d'être en règle :"; grep -l "À COMPLÉTER" *.html

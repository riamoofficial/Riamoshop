"""Bot Telegram RIAMO SHOP
- /start : accueil + catalogue (lit produits.json)
- Commande guidée : article -> taille -> couleur -> adresse -> envoyée à toi
- /publier : publie tes annonces dans ton canal (toi seulement)
- /monid : affiche ton identifiant Telegram
Lancer :  python bot.py
"""
import os, json, html, base64, time
import requests


def charger_env():
    env = {}
    try:
        with open(".env", encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if "=" in ligne and not ligne.startswith("#"):
                    k, v = ligne.split("=", 1)
                    env[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    return env


ENV = charger_env()
TOKEN = ENV.get("BOT_TOKEN")
CHANNEL = ENV.get("CHANNEL", "")      # ex: @riamoshop
ADMIN = ENV.get("ADMIN_ID", "")       # ton identifiant (voir /monid)
BOT_NAME = ENV.get("BOT_NAME", "riamoshop_bot")
if not TOKEN:
    raise SystemExit("BOT_TOKEN introuvable dans le fichier .env")
API = "https://api.telegram.org/bot" + TOKEN + "/"
ETAT = {}  # commandes en cours : chat -> infos


def call(methode, data=None, files=None):
    try:
        r = requests.post(API + methode, data=data, files=files, timeout=60)
        j = r.json()
        if not j.get("ok"):
            print("Erreur Telegram :", j.get("description"))
        return j
    except Exception as e:
        print("Erreur réseau :", e)
        return {}


def texte(chat, msg, markup=None):
    d = {"chat_id": chat, "text": msg}
    if markup:
        d["reply_markup"] = markup
    return call("sendMessage", d)


def kb(rows):
    return json.dumps({"inline_keyboard": rows})


def produits():
    with open("produits.json", encoding="utf-8") as f:
        return json.load(f)["produits"]


def trouver(pid):
    return next((p for p in produits() if p["id"] == pid), None)


def eur(n):
    n = float(n)
    return (str(int(n)) if n == int(n) else "%.2f" % n).replace(".", ",") + " €"


def legende(p):
    t = "<b>%s</b>\n" % html.escape(p["nom"])
    if p.get("prixBarre"):
        t += "💰 %s (au lieu de <s>%s</s>)\n" % (eur(p["prix"]), eur(p["prixBarre"]))
    else:
        t += "💰 %s\n" % eur(p["prix"])
    if p.get("tailles"):
        t += "📏 Tailles : " + ", ".join(p["tailles"]) + "\n"
    if p.get("couleurs"):
        t += "🎨 Couleurs : " + ", ".join(p["couleurs"]) + "\n"
    if p.get("description"):
        t += "\n" + html.escape(p["description"]) + "\n"
    for c in p.get("caracteristiques", [])[:4]:
        t += "• " + html.escape(c) + "\n"
    if p.get("indisponible"):
        t += "\n❌ Épuisé"
    return t


def envoyer_photo(chat, p, legende_txt, markup=None):
    data = {"chat_id": chat, "caption": legende_txt, "parse_mode": "HTML"}
    if markup:
        data["reply_markup"] = markup
    imgs = p.get("images") or []
    src = imgs[0]["src"] if imgs else ""
    if src.startswith("data:"):  # photo ajoutée depuis l'admin du site
        raw = base64.b64decode(src.split(",", 1)[1])
        return call("sendPhoto", data, {"photo": ("photo.jpg", raw)})
    if src and os.path.exists(src):
        with open(src, "rb") as f:
            return call("sendPhoto", data, {"photo": f})
    data["text"] = data.pop("caption")  # pas de photo : texte seul
    return call("sendMessage", data)


def accueil(chat):
    texte(chat, "Bienvenue chez RIAMO SHOP 🖤\nMode homme : parkas, doudounes, vestes…\n\nQue veux-tu faire ?",
          kb([[{"text": "🛍 Voir les articles", "callback_data": "liste"}]]))


def liste(chat):
    rows = [[{"text": "%s — %s" % (p["nom"], eur(p["prix"])), "callback_data": "voir:" + p["id"]}]
            for p in produits() if not p.get("indisponible")]
    texte(chat, "Nos articles :", kb(rows))


def voir(chat, pid):
    p = trouver(pid)
    if not p:
        return texte(chat, "Article introuvable.")
    markup = None
    if not p.get("indisponible"):
        markup = kb([[{"text": "🛒 Commander", "callback_data": "cmd:" + pid}],
                     [{"text": "⬅ Retour", "callback_data": "liste"}]])
    envoyer_photo(chat, p, legende(p), markup)


def choisir_taille(chat, pid):
    p = trouver(pid)
    tailles = p.get("tailles") or []
    if not tailles:
        return choisir_couleur(chat, pid, "-")
    b = [{"text": s, "callback_data": "sz:%s:%s" % (pid, s)} for s in tailles]
    texte(chat, "Choisis ta taille :", kb([b[i:i + 3] for i in range(0, len(b), 3)]))


def choisir_couleur(chat, pid, taille):
    p = trouver(pid)
    c = p.get("couleurs") or []
    if len(c) <= 1:
        return demander_adresse(chat, pid, taille, c[0] if c else "-")
    b = [{"text": x, "callback_data": "co:%s:%s:%d" % (pid, taille, i)} for i, x in enumerate(c)]
    texte(chat, "Choisis ta couleur :", kb([b[i:i + 2] for i in range(0, len(b), 2)]))


def demander_adresse(chat, pid, taille, couleur):
    ETAT[chat] = {"pid": pid, "taille": taille, "couleur": couleur}
    texte(chat, "Dernière étape : envoie en UN seul message ton nom, ton adresse de livraison et ton téléphone.")


def finaliser(chat, m):
    e = ETAT.pop(chat)
    p = trouver(e["pid"])
    u = m.get("from", {})
    recap = ("🛒 NOUVELLE COMMANDE\n\nArticle : %s\nTaille : %s\nCouleur : %s\nPrix : %s\n\n"
             "Client : %s (@%s, id %s)\nInfos : %s") % (
        p["nom"], e["taille"], e["couleur"], eur(p["prix"]),
        u.get("first_name", ""), u.get("username", "-"), u.get("id", ""), m["text"])
    if ADMIN:
        texte(ADMIN, recap)
    texte(chat, "✅ Merci ! Ta commande est bien reçue, on te recontacte très vite pour la confirmation.")


PUB = "publie.json"  # mémoire des annonces déjà publiées dans le canal


def deja_publies():
    try:
        with open(PUB, encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()


def noter_publies(ids):
    with open(PUB, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f)


def publier(chat, tout=False):
    if str(chat) != ADMIN:
        return texte(chat, "Commande réservée au propriétaire de la boutique.")
    if not CHANNEL:
        return texte(chat, "CHANNEL manquant dans .env (ex: CHANNEL=@riamoshop)")
    faits = set() if tout else deja_publies()
    n = 0
    for p in produits():
        if p.get("indisponible") or p["id"] in faits:
            continue
        markup = kb([[{"text": "🛒 Commander", "url": "https://t.me/%s?start=%s" % (BOT_NAME, p["id"])}]])
        r = envoyer_photo(CHANNEL, p, legende(p), markup)
        if r.get("ok"):
            faits.add(p["id"])
            noter_publies(faits)
            n += 1
        time.sleep(1)
    if n:
        texte(chat, "✅ %d annonce(s) publiée(s) dans %s" % (n, CHANNEL))
    else:
        texte(chat, "Rien de nouveau à publier.")


def traiter(u):
    if "callback_query" in u:
        q = u["callback_query"]
        chat = q["message"]["chat"]["id"]
        call("answerCallbackQuery", {"callback_query_id": q["id"]})
        a = q["data"].split(":")
        if a[0] == "liste":
            liste(chat)
        elif a[0] == "voir":
            voir(chat, a[1])
        elif a[0] == "cmd":
            choisir_taille(chat, a[1])
        elif a[0] == "sz":
            choisir_couleur(chat, a[1], a[2])
        elif a[0] == "co":
            demander_adresse(chat, a[1], a[2], trouver(a[1])["couleurs"][int(a[3])])
        return
    m = u.get("message")
    if not m or "text" not in m:
        return
    chat = m["chat"]["id"]
    txt = m["text"].strip()
    if txt.startswith("/start"):
        ETAT.pop(chat, None)
        parts = txt.split()
        voir(chat, parts[1]) if len(parts) > 1 else accueil(chat)
    elif txt == "/produits":
        liste(chat)
    elif txt == "/monid":
        texte(chat, "Ton identifiant : %s" % chat)
    elif txt == "/publier":
        publier(chat)
    elif txt == "/publiertout":
        publier(chat, True)
    elif chat in ETAT:
        finaliser(chat, m)
    else:
        accueil(chat)


def main():
    print("Bot RIAMO SHOP démarré. Ctrl+C pour arrêter.")
    offset = 0
    while True:
        j = call("getUpdates", {"offset": offset, "timeout": 30})
        for u in j.get("result", []):
            offset = u["update_id"] + 1
            try:
                traiter(u)
            except Exception as e:
                print("Erreur :", e)
        if not j:
            time.sleep(5)


if __name__ == "__main__":
    main()

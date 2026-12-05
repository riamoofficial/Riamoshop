/* RIAMO – affiliation Amazon. UNE seule ligne à changer : ton identifiant partenaire.
   Le même fichier sert pour tous tes sites (copie-le dans chaque projet). */
var AMAZON_TAG = "riamo01-XX"; // remplace par ton ID exact (ex : riamo01-21)
(function () {
  function lien(asin) {
    return "https://www.amazon.fr/dp/" + encodeURIComponent(asin) + "?tag=" + encodeURIComponent(AMAZON_TAG);
  }
  window.amazonLien = lien;
  if (/XX$/.test(AMAZON_TAG)) console.warn("Affiliation : identifiant partenaire non renseigné.");
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-amz]").forEach(function (a) {
      a.href = lien(a.getAttribute("data-amz"));
      a.rel = "sponsored nofollow noopener";
      a.target = "_blank";
    });
    var p = document.createElement("p");
    p.style.cssText = "text-align:center;font-size:12px;opacity:.75;padding:10px 16px;margin:0";
    p.textContent = "En tant que Partenaire Amazon, je réalise un bénéfice sur les achats remplissant les conditions requises.";
    document.body.appendChild(p);
  });
})();

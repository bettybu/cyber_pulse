// ---------------------------------------------------------------------------
// 1. Filtrowanie
// - Wersja statyczna (GitHub Pages, data-static="1"): brak serwera, więc filtrujemy karty w JS.
// - Wersja Flask: zmiana listy rozwijanej od razu wysyła formularz (filtrowanie robi serwer).
// ---------------------------------------------------------------------------
(function () {
    const form = document.getElementById("filters");
    if (!form) return;

    const isStatic = document.body.dataset.static === "1";
    const q = document.getElementById("q");
    const selects = ["source", "lang", "kind"].map((id) => document.getElementById(id));

    if (!isStatic) {
        selects.forEach((el) => el.addEventListener("change", () => form.submit()));
        return;
    }

    const cards = Array.from(document.querySelectorAll(".card:not([data-fixed])"));
    const count = document.getElementById("count");
    const emptyMsg = document.getElementById("empty-js");
    const total = cards.length;

    function apply() {
        const needle = q.value.trim().toLowerCase();
        const [source, lang, kind] = selects.map((el) => el.value);
        let shown = 0;
        cards.forEach((card) => {
            const ok =
                (!source || card.dataset.source === source) &&
                (!lang || card.dataset.lang === lang) &&
                (!kind || card.dataset.kind === kind) &&
                (!needle || card.dataset.text.includes(needle));
            card.hidden = !ok;
            if (ok) shown += 1;
        });
        count.innerHTML = `Showing <strong>${shown}</strong> of ${total} articles`;
        emptyMsg.hidden = shown !== 0;
    }

    form.addEventListener("submit", (e) => { e.preventDefault(); apply(); });
    q.addEventListener("input", apply);
    selects.forEach((el) => el.addEventListener("change", apply));
    document.getElementById("reset").addEventListener("click", (e) => {
        e.preventDefault();
        q.value = "";
        selects.forEach((el) => { el.value = ""; });
        apply();
    });
})();

// ---------------------------------------------------------------------------
// 2. ❄️ Tryb śniegu (v2.1)
// Przycisk włącza/wyłącza padający śnieg. Wybór zapamiętujemy w przeglądarce
// (localStorage), żeby po odświeżeniu strony śnieg dalej padał.
// ---------------------------------------------------------------------------
(function () {
    const button = document.getElementById("snow-toggle");
    if (!button) return;

    const FLAKES = 45;
    const STORAGE_KEY = "cyberpulse-snow";
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let layer = null;

    function random(min, max) {
        return Math.random() * (max - min) + min;
    }

    function startSnow() {
        layer = document.createElement("div");
        layer.id = "snow-layer";
        layer.setAttribute("aria-hidden", "true");   // czytniki ekranu pomijają dekorację
        for (let i = 0; i < FLAKES; i++) {
            const flake = document.createElement("span");
            flake.className = "snowflake";
            flake.textContent = Math.random() < 0.5 ? "❄" : "•";
            flake.style.left = random(0, 100) + "vw";
            flake.style.fontSize = random(8, 20) + "px";
            flake.style.animationDuration = random(7, 16) + "s";
            flake.style.animationDelay = -random(0, 16) + "s";   // płatki startują na różnych wysokościach
            flake.style.setProperty("--drift", random(-60, 60) + "px");
            if (reducedMotion) flake.style.top = random(0, 100) + "vh";
            layer.appendChild(flake);
        }
        document.body.appendChild(layer);
    }

    function stopSnow() {
        if (layer) layer.remove();
        layer = null;
    }

    function setSnow(on) {
        on ? startSnow() : stopSnow();
        button.setAttribute("aria-pressed", String(on));
        try { localStorage.setItem(STORAGE_KEY, on ? "on" : "off"); } catch (e) { /* brak dostępu do pamięci - trudno */ }
    }

    button.addEventListener("click", () => setSnow(!layer));

    let saved = null;
    try { saved = localStorage.getItem(STORAGE_KEY); } catch (e) { /* jw. */ }
    if (saved === "on") setSnow(true);
})();

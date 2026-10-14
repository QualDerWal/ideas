# spiel2026

SPIEL Essen 2026 (22.–25. Oktober, Messe Essen): persönliche Merkliste mit Hallenplänen.

- `index.html` – komplette App (HTML, CSS, JS und die Spieldatenbank in einer Datei)
- `plans/` – nachgezeichnete Hallenpläne als SVG (Hallen 1–8, Galeria)

## Starten

`index.html` im Browser öffnen. Falls Pläne nicht laden:

```
python3 -m http.server 8000
```

und dann http://localhost:8000 aufrufen.

Änderungen an der Merkliste werden im Browser (localStorage) gespeichert.

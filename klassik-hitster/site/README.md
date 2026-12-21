# Klassik Hitster

Ein selbst gebautes Musikquiz im Stil von Hitster, nur mit klassischer Musik: 120 Karten von Bach bis Holst. Jede Karte hat vorne einen QR-Code und hinten die Lösung.

Diese Seite ist der Abspieler dazu. Wer eine Karte scannt, sieht nur die Kartennummer und einen Play-Knopf. Titel und Komponist werden nicht verraten.

**Zum Spiel:** https://ggruenthaler.github.io/klassik-hitster/

## So wird gespielt

1. Karten mischen und als Stapel mit der QR-Seite nach oben hinlegen.
2. Wer an der Reihe ist, scannt die oberste Karte mit der Handykamera und tippt auf Play. Ein Ring um den Play-Knopf zeigt, wie viel von den 30 Sekunden schon vorbei ist, dann stoppt die Musik. Sind alle einverstanden, läuft sie mit „Weiterhören“ ohne Limit weiter.
3. Komponist, Werk oder beides raten. Wer nicht weiterkommt, klappt unter dem Stück den „Hinweis“ auf. Über „Andere Karte“ lässt sich direkt die nächste Kartennummer eingeben.
4. Karte umdrehen, Antwort prüfen, Punkte notieren.

| Antwort | Punkte |
|---|---|
| Komponist richtig | 1 |
| Werk richtig | 1 |
| Beides richtig | 3 |

Wer zuerst 15 Punkte hat, gewinnt. Sinngemäß richtig reicht, Opus-Nummern muss niemand kennen.

### Zeitstrahl-Modus

Die zweite Spielart folgt den Regeln des Original-Hitster: Statt Punkte zu sammeln, legt man jede Karte nach ihrem Entstehungsjahr an die richtige Stelle des eigenen Zeitstrahls. Wer Komponist und Werk nennt, verdient Token. Mit Token kann man Karten überspringen, fremde Karten klauen oder eine Karte kaufen. Wer zuerst 10 Karten richtig liegen hat, gewinnt. Die genauen Regeln stehen auf der zweiten Anleitungsseite im PDF.

Ohne Karte geht es auch: Auf der Startseite lässt sich eine Kartennummer von 1 bis 120 eintippen.

## Was man braucht

- Die ausgedruckten Karten (PDF, beidseitig gedruckt und zugeschnitten)
- Ein Handy mit Internet

Eine App oder ein Konto ist nicht nötig, und es läuft keine Werbung.

## Dateien

| Datei | Zweck |
|---|---|
| `index.html` | Der Abspieler. Enthält die Zuordnung von Kartennummer zu Aufnahme. |
| `quellen.html` | Liste aller Aufnahmen mit Link zur Lizenzseite. Achtung: verrät alle Lösungen. |
| `check.html` | Technische Tonprüfung der Aufnahmen (Stille am Anfang, Pegel, Mono). Verrät keine Lösungen. |
| `README.md` | Diese Beschreibung |

## Technik

- Eine einzelne statische HTML-Seite, gehostet über GitHub Pages.
- Die Karten verlinken auf `?n=<Kartennummer>`, zum Beispiel `?n=17`.
- Die Musik wird direkt von Wikimedia Commons gestreamt. Im Repo liegen keine Audiodateien.
- Für jede Karte ist zuerst eine MP3-Fassung hinterlegt und als Ersatz die Originaldatei.
- `?test=1` prüft nacheinander alle 120 Aufnahmen und meldet, welche Karten nicht laden.

## Aufnahmen und Lizenzen

Alle Aufnahmen stammen von [Wikimedia Commons](https://commons.wikimedia.org/) und sind gemeinfrei oder unter einer freien Creative-Commons-Lizenz veröffentlicht. Interpreten, Urheber und die jeweilige Lizenz stehen auf der Dateiseite, die in `quellen.html` verlinkt ist.

Falls eine Aufnahme dort umbenannt oder gelöscht wird, lädt die betroffene Karte nicht mehr. Dann muss der Eintrag in `index.html` angepasst werden.

Dies ist ein privates Bastelprojekt und steht in keiner Verbindung zum Spiel „Hitster“ oder dessen Hersteller.

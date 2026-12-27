# Design

## Decisions

1. **Verwerfen statt übertragen:** Beim Loslassen muss der Block an seiner Stelle noch derselbe sein. Ihn im neuen Plan zu suchen, wäre Raten.
2. **`_drag` nach dem Zeichnen und beim Entfernen der Karte aufräumen,** wenn das Element nicht mehr im Dokument ist. Listener am Fenster hätten denselben Sonderfall am Element.

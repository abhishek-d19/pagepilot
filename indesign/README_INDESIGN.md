# PagePilot InDesign Script

1. Open Adobe InDesign on your Mac, then open **Window > Utilities > Scripts**.
2. Right-click the **User** folder inside the Scripts panel and choose **Reveal in Finder**.
3. Copy `indesign/pagepilot_import.jsx` (or keep a symlink/alias pointing to it inside the project folder so relative paths to `data/xml/chapter.xml` work).
4. In InDesign's Scripts panel, double-click `pagepilot_import.jsx` to run it.
5. Expect an A4 document with styled questions, blue italic `$...$` math (via GREP), `A-Parent` headers/page numbers, and `output/indesign_output.pdf`.

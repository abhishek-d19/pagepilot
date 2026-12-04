// PagePilot — Adobe InDesign ExtendScript (Mac M2 / CC)
// Imports data/xml/chapter.xml, applies Paragraph + GREP styles, autoflows pages,
// sets up A-Parent running header & page numbers, and exports output/indesign_output.pdf.

#target indesign

(function () {
    // 0. Resolve paths relative to this script: <projectRoot>/indesign/pagepilot_import.jsx
    var scriptFile, projectRoot, xmlFile, pdfFile;
    try {
        scriptFile = new File($.fileName);
        projectRoot = scriptFile.parent.parent;
        xmlFile = new File(projectRoot.fsName + "/data/xml/chapter.xml");
        pdfFile = new File(projectRoot.fsName + "/output/indesign_output.pdf");

        if (!xmlFile.exists) {
            alert("Step 0 (Paths): XML file not found:\n" + xmlFile.fsName);
            return;
        }
        if (!pdfFile.parent.exists) {
            pdfFile.parent.create();
        }
    } catch (e) {
        alert("Step 0 (Paths) failed:\n" + e.message);
        return;
    }

    // 1. Create a new A4 document with margins and 1 column
    var doc;
    var topM = 20, botM = 20, leftM = 18, rightM = 18;
    var pageW = 210, pageH = 297; // A4 in mm
    try {
        doc = app.documents.add();
        doc.viewPreferences.horizontalMeasurementUnits = MeasurementUnits.MILLIMETERS;
        doc.viewPreferences.verticalMeasurementUnits = MeasurementUnits.MILLIMETERS;
        doc.documentPreferences.pageSize = "A4";
        doc.documentPreferences.facingPages = false;

        doc.marginPreferences.top = topM;
        doc.marginPreferences.bottom = botM;
        doc.marginPreferences.left = leftM;
        doc.marginPreferences.right = rightM;
        doc.marginPreferences.columnCount = 1;

        var firstMargin = doc.pages[0].marginPreferences;
        firstMargin.top = topM;
        firstMargin.bottom = botM;
        firstMargin.left = leftM;
        firstMargin.right = rightM;
        firstMargin.columnCount = 1;
    } catch (e) {
        alert("Step 1 (Create Document) failed:\n" + e.message);
        return;
    }

    // Helper to create/get a Paragraph Style safely
    function makeParaStyle(name, sizePt, leadingPt, spaceBeforeMm, spaceAfterMm, leftIndentMm, bold) {
        var s = doc.paragraphStyles.itemByName(name);
        if (!s.isValid) {
            s = doc.paragraphStyles.add({ name: name });
        }
        s.pointSize = sizePt;
        s.leading = leadingPt;
        s.spaceBefore = spaceBeforeMm;
        s.spaceAfter = spaceAfterMm;
        s.leftIndent = leftIndentMm;
        try {
            s.appliedFont = app.fonts.itemByName("Minion Pro");
        } catch (err1) {
            try { s.appliedFont = app.fonts.itemByName("Times New Roman"); } catch (err2) {}
        }
        if (bold) {
            try { s.fontStyle = "Bold"; } catch (err3) {}
        }
        return s;
    }

    // 2. Create Paragraph Styles
    var stTitle, stTheory, stStem, stOption, stAnswer, stSolution;
    try {
        stTitle    = makeParaStyle("ChapterTitle", 18, 22, 0, 6, 0, true);
        stTheory   = makeParaStyle("Theory",       10.5, 15, 3, 4, 4, false);
        stStem     = makeParaStyle("QuestionStem", 11, 15.5, 4, 2, 0, false);
        stOption   = makeParaStyle("Option",       10.5, 14, 0.5, 0.5, 6, false);
        stAnswer   = makeParaStyle("Answer",       10.5, 14, 2, 1, 0, true);
        stSolution = makeParaStyle("Solution",     10, 14, 1, 4, 4, false);
    } catch (e) {
        alert("Step 2 (Paragraph Styles) failed:\n" + e.message);
        return;
    }

    // 3. Create Character Style "MathInline" + GREP style for $...$
    var mathCharStyle;
    try {
        var mathColor = doc.colors.itemByName("MathBlue");
        if (!mathColor.isValid) {
            mathColor = doc.colors.add({
                name: "MathBlue",
                model: ColorModel.PROCESS,
                space: ColorSpace.RGB,
                colorValue: [20, 75, 160]
            });
        }
        mathCharStyle = doc.characterStyles.itemByName("MathInline");
        if (!mathCharStyle.isValid) {
            mathCharStyle = doc.characterStyles.add({ name: "MathInline" });
        }
        mathCharStyle.fillColor = mathColor;
        try { mathCharStyle.fontStyle = "Italic"; } catch (errStyle) {}

        var grepTargets = [stStem, stOption, stSolution, stTheory];
        for (var i = 0; i < grepTargets.length; i++) {
            var grep = grepTargets[i].nestedGrepStyles.add();
            grep.appliedCharacterStyle = mathCharStyle;
            grep.grepExpression = "\\$[^$]+\\$";
        }
    } catch (e) {
        alert("Step 3 (MathInline & GREP Styles) failed:\n" + e.message);
        return;
    }

    // 4. Create XML Tag Mappings (matching data/xml/chapter.xml)
    try {
        var tagMap = [
            ["chapter",  stTitle],
            ["theory",   stTheory],
            ["question", stStem],
            ["number",   stStem],
            ["stem",     stStem],
            ["option",   stOption],
            ["answer",   stAnswer],
            ["solution", stSolution],
            ["figure",   stOption]
        ];
        for (var t = 0; t < tagMap.length; t++) {
            var tagName = tagMap[t][0];
            var tag = doc.xmlTags.itemByName(tagName);
            if (!tag.isValid) {
                tag = doc.xmlTags.add(tagName);
            }
            doc.xmlImportMaps.add(tag, tagMap[t][1]);
        }
    } catch (e) {
        alert("Step 4 (XML Tag Mappings) failed:\n" + e.message);
        return;
    }

    // 5. Set up Parent Page ("A-Parent") with running header & auto page number
    var parentPage;
    try {
        parentPage = doc.masterSpreads[0];
        parentPage.name = "A-Parent";
        var mPage = parentPage.pages[0];

        var headerFrame = mPage.textFrames.add({
            geometricBounds: [8, leftM, 15, pageW - rightM]
        });
        headerFrame.contents = "PagePilot | Kinematics";
        headerFrame.paragraphs[0].pointSize = 9;
        headerFrame.paragraphs[0].justification = Justification.RIGHT_ALIGN;

        var footerFrame = mPage.textFrames.add({
            geometricBounds: [pageH - 14, leftM, pageH - 8, pageW - rightM]
        });
        footerFrame.contents = "Page ";
        footerFrame.insertionPoints[-1].contents = SpecialCharacters.AUTO_PAGE_NUMBER;
        footerFrame.paragraphs[0].pointSize = 9;
        footerFrame.paragraphs[0].justification = Justification.CENTER_ALIGN;

        doc.pages[0].appliedMaster = parentPage;
    } catch (e) {
        alert("Step 5 (Parent Page A-Parent) failed:\n" + e.message);
        return;
    }

    // 6. Import XML into main text frame with autoflow and apply tag-to-style mapping
    try {
        doc.xmlImportPreferences.ignoreWhitespace = true;
        doc.importXML(xmlFile);

        var mainFrame = doc.pages[0].textFrames.add({
            geometricBounds: [topM, leftM, pageH - botM, pageW - rightM]
        });
        mainFrame.placeXML(doc.xmlElements[0]);

        // Autoflow overflowing text across new pages
        var currentFrame = mainFrame;
        var safety = 0;
        while (currentFrame.overflows && safety < 50) {
            var newPage = doc.pages.add();
            newPage.appliedMaster = parentPage;
            var nextFrame = newPage.textFrames.add({
                geometricBounds: [topM, leftM, pageH - botM, pageW - rightM]
            });
            currentFrame.nextTextFrame = nextFrame;
            currentFrame = nextFrame;
            safety++;
        }

        doc.mapXMLTagsToStyles();
    } catch (e) {
        alert("Step 6 (Import XML & Autoflow) failed:\n" + e.message);
        return;
    }

    // 7. Export PDF to output/indesign_output.pdf
    try {
        doc.exportFile(ExportFormat.PDF_TYPE, pdfFile, false);
        alert("PagePilot InDesign import complete!\nPDF exported to:\n" + pdfFile.fsName);
    } catch (e) {
        alert("Step 7 (Export PDF) failed:\n" + e.message);
        return;
    }
})();

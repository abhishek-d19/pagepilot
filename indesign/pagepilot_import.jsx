// PagePilot — Adobe InDesign ExtendScript (Mac M2 / CC 2027)
// Imports data/xml/chapter.xml, converts $...$ math for readable PDF typesetting,
// places inline figures with Auto leading, applies keep-with-next rules,
// sets A-Parent headers/page numbers, and exports PDF + Page 1 & 2 PNG previews.

#target indesign

(function () {
    var projectRoot, xmlFile, pdfFile, png1File, png2File, logFile;
    var logLines = [];

    function writeLog(msg) {
        logLines.push(msg);
        if (logFile) {
            try {
                logFile.open("w");
                logFile.encoding = "UTF-8";
                logFile.write(logLines.join("\n") + "\n");
                logFile.close();
            } catch (ignore) {}
        }
    }

    function failStep(stepName, err) {
        var msg = stepName + " failed: " + (err && err.message ? err.message : err);
        writeLog("[ERROR] " + msg);
        alert(msg);
    }

    // 0. Resolve project root: scriptArgs -> /tmp/pagepilot_root.txt -> File($.fileName).parent.parent
    try {
        var rootPath = "";
        if (app.scriptArgs && app.scriptArgs.isDefined("pagepilot_root")) {
            rootPath = app.scriptArgs.getValue("pagepilot_root");
        }
        if (!rootPath) {
            var tmpCfg = new File("/tmp/pagepilot_root.txt");
            if (tmpCfg.exists) {
                tmpCfg.open("r");
                rootPath = tmpCfg.read().replace(/[\r\n]+$/g, "");
                tmpCfg.close();
            }
        }
        projectRoot = rootPath ? new Folder(rootPath) : new File($.fileName).parent.parent;

        var reportsDir = new Folder(projectRoot.fsName + "/reports");
        if (!reportsDir.exists) reportsDir.create();
        logFile = new File(reportsDir.fsName + "/indesign_log.txt");

        xmlFile  = new File(projectRoot.fsName + "/data/xml/chapter.xml");
        pdfFile  = new File(projectRoot.fsName + "/output/indesign_output.pdf");
        png1File = new File(projectRoot.fsName + "/output/page1_preview.png");
        png2File = new File(projectRoot.fsName + "/output/page2_preview.png");

        writeLog("Step 0 (Paths): projectRoot = " + projectRoot.fsName);
        if (!xmlFile.exists) {
            failStep("Step 0 (Paths)", "XML file not found: " + xmlFile.fsName);
            return;
        }
        if (!pdfFile.parent.exists) pdfFile.parent.create();
        writeLog("Step 0 (Paths): OK");
    } catch (e) {
        failStep("Step 0 (Paths)", e);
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
        writeLog("Step 1 (Create Document): OK");
    } catch (e) {
        failStep("Step 1 (Create Document)", e);
        return;
    }

    // Helper to create/get a Paragraph Style safely
    function makeParaStyle(name, sizePt, leadingVal, spaceBeforeMm, spaceAfterMm, leftIndentMm, bold, colorObj, keepTogether, keepNextCount) {
        var s = doc.paragraphStyles.itemByName(name);
        if (!s.isValid) s = doc.paragraphStyles.add({ name: name });
        s.pointSize = sizePt;
        s.leading = leadingVal;
        s.spaceBefore = spaceBeforeMm;
        s.spaceAfter = spaceAfterMm;
        s.leftIndent = leftIndentMm;
        s.keepLinesTogether = !!keepTogether;
        s.keepWithNext = keepNextCount || 0;
        if (colorObj) s.fillColor = colorObj;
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

    // 2. Create Paragraph Styles (all body/option/solution >= 10pt, sensible leading & keep rules)
    var stTitle, stTheoryHead, stTheory, stStem, stFig, stOption, stAnswer, stSolution, stMissingFig;
    try {
        var errRed = doc.colors.itemByName("ErrorRed");
        if (!errRed.isValid) {
            errRed = doc.colors.add({
                name: "ErrorRed",
                model: ColorModel.PROCESS,
                space: ColorSpace.RGB,
                colorValue: [200, 30, 30]
            });
        }

        stTitle      = makeParaStyle("ChapterTitle",  20,   26,           0,   6,   0, true,  null,   true,  1);
        stTheoryHead = makeParaStyle("TheoryHeading", 11,   16,           4,   1.5, 0, true,  null,   true,  1);
        stTheory     = makeParaStyle("Theory",        10.5, 15.5,         1,   2,   4, false, null,   false, 0);
        stStem       = makeParaStyle("QuestionStem",  11,   16,           5.5, 2,   0, false, null,   true,  1);
        stFig        = makeParaStyle("FigurePara",    10,   Leading.AUTO, 2,   2,   7, false, null,   true,  1);
        stOption     = makeParaStyle("Option",        10.5, 15,           0.5, 0.5, 7, false, null,   true,  1);
        stAnswer     = makeParaStyle("Answer",        10.5, 15,           2,   1,   0, true,  null,   true,  0);
        stSolution   = makeParaStyle("Solution",      10.5, 15.5,         1,   3.5, 4, false, null,   false, 0);
        stMissingFig = makeParaStyle("MissingFigure", 10,   14,           1.5, 2,   7, true,  errRed, true,  1);
        writeLog("Step 2 (Paragraph Styles): OK");
    } catch (e) {
        failStep("Step 2 (Paragraph Styles)", e);
        return;
    }

    // 3. Create Character Style "MathInline" (applied programmatically to converted math spans)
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
        writeLog("Step 3 (MathInline Character Style): OK");
    } catch (e) {
        failStep("Step 3 (MathInline Character Style)", e);
        return;
    }

    // 4. Create XML Tag Mappings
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
            ["figure",   stFig]
        ];
        for (var t = 0; t < tagMap.length; t++) {
            var tagName = tagMap[t][0];
            var tag = doc.xmlTags.itemByName(tagName);
            if (!tag.isValid) tag = doc.xmlTags.add(tagName);
            doc.xmlImportMaps.add(tag, tagMap[t][1]);
        }
        writeLog("Step 4 (XML Tag Mappings): OK");
    } catch (e) {
        failStep("Step 4 (XML Tag Mappings)", e);
        return;
    }

    // 5. Set up Parent Page ("A-Parent") with running header & auto page number
    var parentPage;
    try {
        parentPage = doc.masterSpreads[0];
        try {
            parentPage.namePrefix = "A";
            parentPage.baseName = "Parent";
        } catch (errName) {}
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
        writeLog("Step 5 (Parent Page A-Parent): OK");
    } catch (e) {
        failStep("Step 5 (Parent Page A-Parent)", e);
        return;
    }

    // Convert LaTeX expression (without $) into clean readable text for InDesign PDF only
    function latexToReadable(expr) {
        var s = expr;
        try {
            s = s.replace(/\\text\{([^{}]*)\}/g, "$1");
            // Simple \frac{a}{b} -> a/b for single chars/digits, else (a)/(b)
            for (var iter = 0; iter < 3; iter++) {
                s = s.replace(/\\frac\{([^{}]+)\}\{([^{}]+)\}/g, function (_, num, den) {
                    var n = /^[A-Za-z0-9]+$/.test(num) ? num : "(" + num + ")";
                    var d = /^[A-Za-z0-9]+$/.test(den) ? den : "(" + den + ")";
                    return n + "/" + d;
                });
            }
            s = s.replace(/\\sqrt\{([^{}]+)\}/g, function (_, inner) {
                return /^[A-Za-z0-9]+$/.test(inner) ? ("√" + inner) : ("√(" + inner + ")");
            });
            s = s.replace(/\^\\circ/g, "°");
            s = s.replace(/\^\{2\}|\^2/g, "²");
            s = s.replace(/\^\{3\}|\^3/g, "³");
            s = s.replace(/\\times/g, "×");
            s = s.replace(/\\cdot/g, "·");
            s = s.replace(/\\approx/g, "≈");
            s = s.replace(/\\leq|\\le/g, "≤");
            s = s.replace(/\\geq|\\ge/g, "≥");
            s = s.replace(/\\theta/g, "θ");
            s = s.replace(/\\sigma/g, "σ");
            s = s.replace(/\\alpha/g, "α");
            s = s.replace(/\\beta/g, "β");
            s = s.replace(/\\Delta/g, "Δ");
            s = s.replace(/\\pi/g, "π");
            s = s.replace(/\\perp/g, "⊥");
            s = s.replace(/\\(sin|cos|tan)/g, "$1");
            s = s.replace(/[{}]/g, "");
        } catch (ignore) {}
        return s;
    }

    function getChildText(el, childTag) {
        for (var k = 0; k < el.xmlElements.length; k++) {
            if (el.xmlElements[k].markupTag.name === childTag) {
                return el.xmlElements[k].contents.replace(/^\s+|\s+$/g, "");
            }
        }
        return "";
    }

    function getAttr(el, attrName) {
        var a = el.xmlAttributes.itemByName(attrName);
        return a.isValid ? a.value : "";
    }

    // Parse $...$ segments, convert math with latexToReadable, append paragraph, and apply MathInline
    function appendParaWithMath(story, rawText, pStyle) {
        var cleanSrc = rawText.replace(/\r/g, "");
        var outStr = "";
        var mathSpans = []; // { start: int, len: int }
        var re = /\$([^$]+)\$/g;
        var lastIdx = 0;
        var match;

        while ((match = re.exec(cleanSrc)) !== null) {
            if (match.index > lastIdx) {
                outStr += cleanSrc.slice(lastIdx, match.index);
            }
            var converted = latexToReadable(match[1]);
            if (converted.length > 0) {
                mathSpans.push({ start: outStr.length, len: converted.length });
                outStr += converted;
            }
            lastIdx = re.lastIndex;
        }
        if (lastIdx < cleanSrc.length) {
            outStr += cleanSrc.slice(lastIdx);
        }

        story.insertionPoints[-1].contents = outStr + "\r";
        var targetIdx = story.paragraphs.length - 1;
        if (targetIdx >= 0) {
            var para = story.paragraphs[targetIdx];
            para.appliedParagraphStyle = pStyle;
            for (var m = 0; m < mathSpans.length; m++) {
                var sp = mathSpans[m];
                try {
                    var rng = para.characters.itemByRange(sp.start, sp.start + sp.len - 1);
                    rng.appliedCharacterStyle = mathCharStyle;
                } catch (ignoreChar) {}
            }
        }
    }

    function appendMultilineWithMath(story, text, pStyle) {
        var lines = text.split(/\r?\n/);
        for (var l = 0; l < lines.length; l++) {
            var line = lines[l].replace(/^\s+|\s+$/g, "");
            if (line.length > 0) {
                appendParaWithMath(story, line, pStyle);
            }
        }
    }

    function appendInlineFigure(story, figName) {
        var figFile = new File(projectRoot.fsName + "/data/assets/" + figName);
        if (figFile.exists) {
            try {
                // Insert inline rectangle on its own paragraph with Auto leading so it never overlaps text
                var ip = story.insertionPoints[-1];
                var rect = ip.rectangles.add();
                rect.anchoredObjectSettings.anchoredPosition = AnchorPosition.INLINE_POSITION;
                rect.geometricBounds = [0, 0, 28, 28]; // 2.8 cm x 2.8 cm (<= 6 cm max)
                rect.place(figFile);
                rect.fit(FitOptions.CONTENT_TO_FRAME);

                story.insertionPoints[-1].contents = "\r";
                var pIdx = story.paragraphs.length - 1;
                if (pIdx >= 0) {
                    story.paragraphs[pIdx].appliedParagraphStyle = stFig;
                }
                writeLog("  Placed inline figure: " + figName);
            } catch (errFig) {
                appendParaWithMath(story, "[Figure error: " + figName + "]", stMissingFig);
                writeLog("  [WARN] Figure error for " + figName + ": " + errFig.message);
            }
        } else {
            appendParaWithMath(story, "[Missing figure: " + figName + "]", stMissingFig);
            writeLog("  Missing figure flagged: " + figName);
        }
    }

    // 6. Parse XML (preserving newlines via E4X XML), build structured book flow, and autoflow
    try {
        doc.importXML(xmlFile);

        xmlFile.open("r");
        xmlFile.encoding = "UTF-8";
        var rawXmlStr = xmlFile.read();
        xmlFile.close();
        // Strip <?xml ...?> processing instruction for E4X XML()
        rawXmlStr = rawXmlStr.replace(/^\s*<\?xml[^?]*\?>\s*/i, "");
        var rootXml = new XML(rawXmlStr);
        var chapterTitle = String(rootXml.@title || "Kinematics");

        var mainFrame = doc.pages[0].textFrames.add({
            geometricBounds: [topM, leftM, pageH - botM, pageW - rightM]
        });
        var story = mainFrame.parentStory;
        var currentFrame = mainFrame;

        function flowIfNeeded() {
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
        }

        appendParaWithMath(story, chapterTitle, stTitle);

        var children = rootXml.children();
        for (var i = 0; i < children.length(); i++) {
            var item = children[i];
            var tagName = String(item.localName());

            if (tagName === "theory") {
                var topic = String(item.@topic || "");
                if (topic) appendParaWithMath(story, "Theory — " + topic, stTheoryHead);
                var tStem = String(item.stem.toString()).replace(/^\s+|\s+$/g, "");
                if (tStem) {
                    // Ensure a space before "Note:" and split formulas onto separate paragraphs
                    tStem = tStem.replace(/([^\s])Note:/g, "$1 Note:");
                    appendMultilineWithMath(story, tStem, stTheory);
                }
                var tFigs = item.figure;
                for (var f = 0; f < tFigs.length(); f++) {
                    flowIfNeeded();
                    appendInlineFigure(story, String(tFigs[f]).replace(/^\s+|\s+$/g, ""));
                }
            } else if (tagName === "question") {
                var qNum = String(item.number.toString()).replace(/^\s+|\s+$/g, "");
                var qStem = String(item.stem.toString()).replace(/^\s+|\s+$/g, "");
                var prefix = qNum ? (qNum + ". ") : "";
                appendParaWithMath(story, prefix + qStem, stStem);

                var qFigs = item.figure;
                for (var f2 = 0; f2 < qFigs.length(); f2++) {
                    flowIfNeeded();
                    appendInlineFigure(story, String(qFigs[f2]).replace(/^\s+|\s+$/g, ""));
                }

                var opts = item.option;
                for (var o = 0; o < opts.length(); o++) {
                    var lbl = String(opts[o].@label || "");
                    var optText = String(opts[o].toString()).replace(/^\s+|\s+$/g, "");
                    appendParaWithMath(story, "(" + lbl + ") " + optText, stOption);
                }

                var ans = String(item.answer.toString()).replace(/^\s+|\s+$/g, "");
                if (ans) appendParaWithMath(story, "Answer: " + ans, stAnswer);

                var sol = String(item.solution.toString()).replace(/^\s+|\s+$/g, "");
                if (sol) {
                    sol = sol.replace(/\s*\r?\n\s*/g, " ");
                    appendParaWithMath(story, "Solution: " + sol, stSolution);
                }
            }
            flowIfNeeded();
        }

        if (story.paragraphs.length > 0 && story.paragraphs[-1].contents === "\r") {
            try { story.paragraphs[-1].remove(); } catch (ignoreRem) {}
        }

        flowIfNeeded();

        for (var p = 0; p < doc.pages.length; p++) {
            doc.pages[p].appliedMaster = parentPage;
        }

        writeLog("Step 6 (Structured Flow & Autoflow): OK (" + doc.pages.length + " pages)");
    } catch (e) {
        failStep("Step 6 (Structured Flow & Autoflow)", e);
        return;
    }

    // 7. Export PDF to output/indesign_output.pdf
    try {
        doc.exportFile(ExportFormat.PDF_TYPE, pdfFile, false);
        writeLog("Step 7 (Export PDF): OK -> " + pdfFile.fsName + " (" + doc.pages.length + " pages)");
    } catch (e) {
        failStep("Step 7 (Export PDF)", e);
        return;
    }

    // 8. Export Page 1 & Page 2 PNG previews
    try {
        app.pngExportPreferences.pngExportRange = PNGExportRangeEnum.EXPORT_RANGE;
        app.pngExportPreferences.exportResolution = 150;

        app.pngExportPreferences.pageString = "1";
        doc.exportFile(ExportFormat.PNG_FORMAT, png1File, false);
        writeLog("Step 8a (Export Page 1 PNG): OK -> " + png1File.fsName);

        if (doc.pages.length >= 2) {
            app.pngExportPreferences.pageString = "2";
            doc.exportFile(ExportFormat.PNG_FORMAT, png2File, false);
            writeLog("Step 8b (Export Page 2 PNG): OK -> " + png2File.fsName);
        }
    } catch (e) {
        writeLog("[WARN] Step 8 (Export PNG) skipped: " + e.message);
    }
})();

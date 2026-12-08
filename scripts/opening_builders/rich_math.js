const CN_FONT = "Microsoft YaHei";
const MATH_FONT = "Times New Roman";
const ACCENT_MATH_FONT = "Cambria Math";

const UPRIGHT_WORDS = new Set([
  "up", "dn", "max", "min", "avail", "TT", "app", "tol", "ss", "cl",
  "trans", "new", "steady", "keep", "gcl", "sw", "next", "gcd", "Tr",
  "sin", "cos", "exp", "GCL", "CUC", "CNC"
]);

const UPPER_GREEK = new Set(["Σ", "Γ", "Δ", "Φ", "Ψ", "Ω", "Λ", "Π", "Θ"]);

function isChineseOrFullwidth(ch) {
  const code = ch.charCodeAt(0);
  return (
    (code >= 0x2E80 && code <= 0x9FFF) ||
    (code >= 0xFF00 && code <= 0xFFEF) ||
    "，。；：？！、“”‘’（）【】《》—…".includes(ch)
  );
}

function preprocessMath(expr) {
  // Replace common LaTeX escapes cleanly so backslashes never leak into slides
  let s = expr
    .replace(/\\\{/g, "{")
    .replace(/\\\}/g, "}")
    .replace(/\\%/g, "%")
    .replace(/\\min\b/g, "min")
    .replace(/\\max\b/g, "max")
    .replace(/\\gcd\b/g, "gcd")
    .replace(/\\mathcal\{([A-Za-z]+)\}/g, "$1");
  return s;
}

function emitMathAtom(rawText, baseOpts, scriptMode = null, forceBold = false, forceUpright = false) {
  const text = preprocessMath(rawText);
  if (!text) return [];
  const runs = [];
  const fontSize = baseOpts.fontSize || 9.5;
  const color = baseOpts.color || "000000";
  const baseBold = !!baseOpts.bold || forceBold;

  // Tokenize into: letter+combining_diacritic, multi-letter words, numbers, or single symbols
  const tokenRe = /[A-Za-zα-ωϑϕϵΑ-Ω][\u0300-\u036F]+|[A-Za-z]+|\d+(?:\.\d+)?|./gs;
  let match;
  while ((match = tokenRe.exec(text)) !== null) {
    let tok = match[0];
    if (tok === "\n") {
      if (runs.length > 0) {
        runs[runs.length - 1].options.breakLine = true;
      } else {
        runs.push({ text: "", options: { fontFace: MATH_FONT, fontSize, color, breakLine: true } });
      }
      continue;
    }

    // Add breathing room after top-level commas so preceding subscripts never crash into next variable
    if (tok === "," && scriptMode === null) {
      const rest = text.slice(tokenRe.lastIndex);
      if (rest.length > 0 && rest[0] !== " ") {
        tok = ", ";
      }
    }

    const hasCombining = /[\u0300-\u036F]/.test(tok);
    let isItalic = false;
    let fontFace = hasCombining ? ACCENT_MATH_FONT : MATH_FONT;

    if (isChineseOrFullwidth(tok[0])) {
      fontFace = baseOpts.fontFace || CN_FONT;
      isItalic = false;
    } else if (forceUpright) {
      isItalic = false;
    } else if (hasCombining) {
      const baseCh = tok[0];
      isItalic = !UPPER_GREEK.has(baseCh) && !forceUpright;
    } else if (/^[A-Za-z]+$/.test(tok)) {
      if (UPRIGHT_WORDS.has(tok) || (scriptMode === "sup" && (tok === "T" || tok === "C" || tok === "N"))) {
        isItalic = false;
      } else {
        isItalic = true;
      }
    } else if (/^[α-ωϑϕϵ]$/.test(tok)) {
      isItalic = true;
    } else if (UPPER_GREEK.has(tok)) {
      isItalic = false;
    } else {
      isItalic = false;
    }

    runs.push({
      text: tok,
      options: {
        fontFace,
        fontSize,
        color,
        bold: baseBold,
        italic: isItalic,
        subscript: scriptMode === "sub",
        superscript: scriptMode === "sup",
      },
    });
  }
  return runs;
}

function parseMathSpan(expr, baseOpts = {}) {
  const runs = [];
  let i = 0;
  while (i < expr.length) {
    if (expr.startsWith("\\mathbf{", i)) {
      const end = expr.indexOf("}", i + 8);
      const inner = end !== -1 ? expr.slice(i + 8, end) : expr.slice(i + 8);
      runs.push(...emitMathAtom(inner, baseOpts, null, true, true));
      i = end !== -1 ? end + 1 : expr.length;
    } else if (expr.startsWith("\\mathrm{", i)) {
      const end = expr.indexOf("}", i + 8);
      const inner = end !== -1 ? expr.slice(i + 8, end) : expr.slice(i + 8);
      runs.push(...emitMathAtom(inner, baseOpts, null, false, true));
      i = end !== -1 ? end + 1 : expr.length;
    } else if (expr[i] === "_" || expr[i] === "^") {
      const mode = expr[i] === "_" ? "sub" : "sup";
      i++;
      if (i < expr.length && expr[i] === "{") {
        // Match balanced braces in case of nested expressions
        let depth = 1;
        let end = i + 1;
        while (end < expr.length && depth > 0) {
          if (expr[end] === "{" && expr[end - 1] !== "\\") depth++;
          else if (expr[end] === "}" && expr[end - 1] !== "\\") depth--;
          if (depth > 0) end++;
        }
        const inner = expr.slice(i + 1, end);
        runs.push(...emitMathAtom(inner, baseOpts, mode));
        i = end < expr.length ? end + 1 : expr.length;
      } else if (i < expr.length) {
        let atom = expr[i];
        i++;
        while (i < expr.length && /^[\u0300-\u036F]$/.test(expr[i])) {
          atom += expr[i];
          i++;
        }
        runs.push(...emitMathAtom(atom, baseOpts, mode));
      }
      // If subscript is immediately followed by comma or another letter/Greek symbol, insert thin space so subscript never collides
      if (
        mode === "sub" &&
        i < expr.length &&
        expr[i] !== "^" &&
        expr[i] !== "_" &&
        (expr[i] === "," || /^[A-Za-zα-ωϑϕϵΑ-Ω\\]$/.test(expr[i]))
      ) {
        runs.push({
          text: "\u2009",
          options: {
            fontFace: MATH_FONT,
            fontSize: baseOpts.fontSize || 9.5,
            color: baseOpts.color || "000000",
          },
        });
      }
    } else {
      let nextSpecial = i;
      while (
        nextSpecial < expr.length &&
        expr[nextSpecial] !== "_" &&
        expr[nextSpecial] !== "^" &&
        !expr.startsWith("\\mathbf{", nextSpecial) &&
        !expr.startsWith("\\mathrm{", nextSpecial)
      ) {
        nextSpecial++;
      }
      runs.push(...emitMathAtom(expr.slice(i, nextSpecial), baseOpts, null));
      i = nextSpecial;
    }
  }
  return runs;
}

function rt(str, opts = {}) {
  const fontFace = opts.fontFace || CN_FONT;
  const fontSize = opts.fontSize || 9.2;
  const color = opts.color || "000000";
  const bold = !!opts.bold;
  const italic = !!opts.italic;
  const runs = [];

  const parts = str.split(/(\$[^$]+\$)/g);
  for (const part of parts) {
    if (!part) continue;
    if (part.startsWith("$") && part.endsWith("$") && part.length >= 2) {
      const mathRuns = parseMathSpan(part.slice(1, -1), { fontFace, fontSize, color, bold });
      runs.push(...mathRuns);
    } else {
      const lines = part.split("\n");
      lines.forEach((line, idx) => {
        const isLast = idx === lines.length - 1;
        if (line.length > 0) {
          runs.push({
            text: line,
            options: {
              fontFace,
              fontSize,
              color,
              bold,
              italic,
              breakLine: !isLast,
            },
          });
        } else if (!isLast) {
          if (runs.length > 0 && !runs[runs.length - 1].options.breakLine) {
            runs[runs.length - 1].options.breakLine = true;
          } else {
            runs.push({
              text: "",
              options: { fontFace, fontSize, color, bold, breakLine: true },
            });
          }
        }
      });
    }
  }

  if (opts.breakLine && runs.length > 0) {
    runs[runs.length - 1].options.breakLine = true;
  }
  return runs;
}

module.exports = { rt, CN_FONT, MATH_FONT };

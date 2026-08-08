import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import jsPDF from "jspdf";
import {
  Document,
  Packer,
  Paragraph,
  TextRun,
  HeadingLevel,
  Table,
  TableRow,
  TableCell,
  WidthType,
  AlignmentType,
} from "docx";
import DashboardLayout from "../layouts/Dashboardlayout ";
import PageBanner from "../components/Pagebanner ";
import { COLORS } from "../layouts/AuthLayout";
import { useEditor, DocumentSection, SectionAlign } from "../context/EditorContext";
import { useData } from "../context/DataContext";
import { editorApi } from "../api/editor.api";

/* ---------- Icons ---------- */

// Dedicated icon for this page (document + pen), more descriptive
// than the plain pencil previously used for "Document Editor".
const IconDocEditor = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M14 3H6a2 2 0 00-2 2v14a2 2 0 002 2h12a2 2 0 002-2V9z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M14 3v6h6" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M9 17l1.5-1.5L14 12l2 2-3.5 3.5L11 19l-2-2z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconUndo = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 7v6h6" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M21 17a9 9 0 00-9-9 9 9 0 00-6 2.3L3 13" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconRedo = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M21 7v6h-6" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M3 17a9 9 0 019-9 9 9 0 016 2.3L21 13" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconBold = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M6 4h8a4 4 0 014 4 4 4 0 01-4 4H6zM6 12h9a4 4 0 014 4 4 4 0 01-4 4H6z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconItalic = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M19 4h-7M10 20h7M14 4l-4 16" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconUnderline = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M6 3v7a6 6 0 006 6 6 6 0 006-6V3M4 21h16" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconStrikethrough = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M6 16c0 2.2 2.7 4 6 4s6-1.8 6-4c0-2.2-2.7-4-6-4s-6 1.8-6 4zM18 8c0-2.2-2.7-4-6-4S6 5.8 6 8M3 12h18" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconAlignLeft = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 6h18M3 10h14M3 14h18M3 18h14" strokeLinecap="round" />
  </svg>
);

const IconAlignCenter = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 6h18M6 10h12M3 14h18M6 18h12" strokeLinecap="round" />
  </svg>
);

const IconAlignRight = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 6h18M10 10h14M3 14h18M10 18h14" strokeLinecap="round" />
  </svg>
);

const IconAlignJustify = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 6h18M3 10h18M3 14h18M3 18h18" strokeLinecap="round" />
  </svg>
);

const IconList = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconListOrdered = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconChecklist = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2" strokeLinecap="round" />
    <path d="M9 5a2 2 0 002 2h2a2 2 0 002-2 2 2 0 00-2-2h-2a2 2 0 00-2 2zM9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconTable = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <rect x="3" y="3" width="18" height="18" rx="2" />
    <path d="M3 9h18M3 15h18M9 3v18M15 3v18" strokeLinecap="round" />
  </svg>
);

const IconImage = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <rect x="3" y="3" width="18" height="18" rx="2" />
    <circle cx="8.5" cy="8.5" r="1.5" />
    <path d="M21 15l-5-5L5 21" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconLink = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconCode = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M8 6L3 11l5 5M16 6l5 5-5 5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconQuote = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M10 11h-4a1 1 0 01-1-1v-3a1 1 0 011-1h3a1 1 0 011 1v6c0 2.667-1.5 4-3 4M18 11h-4a1 1 0 01-1-1v-3a1 1 0 011-1h3a1 1 0 011 1v6c0 2.667-1.5 4-3 4" strokeLinecap="round" />
  </svg>
);

const IconDivider = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 12h18" strokeLinecap="round" />
  </svg>
);

const IconSearch = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.3-4.3" strokeLinecap="round" />
  </svg>
);

const IconFullscreen = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M8 3H5a2 2 0 00-2 2v3M16 3h3a2 2 0 012 2v3M8 21H5a2 2 0 01-2-2v-3M16 21h3a2 2 0 002-2v-3" strokeLinecap="round" />
  </svg>
);

const IconMinimize = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M9 3v4a2 2 0 01-2 2H3M21 9h-4a2 2 0 01-2-2V3M3 15h4a2 2 0 012 2v4M15 21v-4a2 2 0 012-2h4" strokeLinecap="round" />
  </svg>
);

const IconSave = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M19 21H5a2 2 0 01-2-2V5a2 2 0 012-2h11l5 5v11a2 2 0 01-2 2z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M17 21v-8H7v8M7 3v5h8" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconPDF = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M14 2v6h6M12 18v-4M12 14c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2M8 18v-4M16 18v-4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconWord = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M14 2v6h6M7 15l2-6 2 6M13 15l-1-3M15 15l2-6 2 6" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconMarkdown = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M3 7l4 10 4-10M7 12l-2.5 4M17 7l4 10 4-10M21 12l-2.5 4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconShare = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <circle cx="18" cy="5" r="3" />
    <circle cx="6" cy="12" r="3" />
    <circle cx="18" cy="19" r="3" />
    <path d="M8.59 13.51l6.83 3.98M15.41 6.51l-6.82 3.98" strokeLinecap="round" />
  </svg>
);

const IconChatBubble = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconCheck = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="2.5">
    <path d="M20 6L9 17l-5-5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconClock = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <circle cx="12" cy="12" r="10" />
    <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/* ---------- Small helpers ---------- */

// Strip HTML down to plain text (word count, char count, search, export).
// Built on a detached DOM node -- never inserted into the document, so
// nothing in it actually executes or fetches.
function stripHtml(html: string): string {
  const div = document.createElement("div");
  div.innerHTML = html || "";
  return div.textContent || div.innerText || "";
}

// Real "X minutes/hours/days ago" label from an actual Date -- used for the
// "Last Updated" row in the sidebar so it reflects the true last-save time
// instead of a hardcoded placeholder.
function formatRelativeTime(date: Date): string {
  const diffMs = Date.now() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return "Just now";
  if (diffMin < 60) return `${diffMin} minute${diffMin > 1 ? "s" : ""} ago`;
  const diffHours = Math.floor(diffMin / 60);
  if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? "s" : ""} ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays} day${diffDays > 1 ? "s" : ""} ago`;
}

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as string);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

/* ------------------------------------------------------------------------
 * REAL EXPORT ENGINE (PDF / DOCX / Markdown)
 * ------------------------------------------------------------------------
 * A section's content is rich HTML (contentEditable output). Instead of
 * exporting three unrelated hacks, we parse that HTML ONCE into a small,
 * shared "block" model (headings, paragraphs with bold/italic/underline/
 * strike runs, lists, checklists, quotes, code, dividers, tables), then
 * each exporter (jsPDF / docx / Markdown) renders that same model in its
 * own format. This is what makes all three "really" reflect the document,
 * not just a stripped-text dump.
 * ---------------------------------------------------------------------- */

interface ExportRun {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  strike?: boolean;
}

type ExportBlock =
  | { type: "heading"; text: string }
  | { type: "paragraph"; runs: ExportRun[] }
  | { type: "list-item"; ordered: boolean; index: number; runs: ExportRun[] }
  | { type: "checklist-item"; checked: boolean; text: string }
  | { type: "quote"; text: string }
  | { type: "code"; text: string }
  | { type: "divider" }
  | { type: "table"; rows: string[][] };

// Recursively turns a node's children into a flat list of styled text runs,
// tracking bold/italic/underline/strike as we descend into <b>/<i>/<u>/<s>.
function collectRuns(
  node: ParentNode,
  style: { bold?: boolean; italic?: boolean; underline?: boolean; strike?: boolean }
): ExportRun[] {
  const runs: ExportRun[] = [];
  node.childNodes.forEach((child) => {
    if (child.nodeType === Node.TEXT_NODE) {
      const text = child.textContent || "";
      if (text) runs.push({ text, ...style });
      return;
    }
    if (child.nodeType !== Node.ELEMENT_NODE) return;
    const el = child as HTMLElement;
    const tag = el.tagName.toLowerCase();
    if (tag === "br") {
      runs.push({ text: "\n" });
      return;
    }
    const nextStyle = {
      bold: style.bold || tag === "b" || tag === "strong",
      italic: style.italic || tag === "i" || tag === "em",
      underline: style.underline || tag === "u",
      strike: style.strike || tag === "s" || tag === "strike" || tag === "del",
    };
    runs.push(...collectRuns(el, nextStyle));
  });
  return runs;
}

// Parses a section's HTML into export blocks (see comment above).
function htmlToBlocks(html: string): ExportBlock[] {
  const container = document.createElement("div");
  container.innerHTML = html || "";
  const blocks: ExportBlock[] = [];

  container.childNodes.forEach((node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = node.textContent?.trim();
      if (text) blocks.push({ type: "paragraph", runs: [{ text }] });
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const el = node as HTMLElement;
    const tag = el.tagName.toLowerCase();

    switch (tag) {
      case "h1":
      case "h2":
      case "h3":
        blocks.push({ type: "heading", text: el.textContent || "" });
        break;
      case "blockquote":
        blocks.push({ type: "quote", text: el.textContent || "" });
        break;
      case "pre":
        blocks.push({ type: "code", text: el.textContent || "" });
        break;
      case "hr":
        blocks.push({ type: "divider" });
        break;
      case "ul":
      case "ol": {
        let idx = 1;
        el.querySelectorAll(":scope > li").forEach((li) => {
          blocks.push({
            type: "list-item",
            ordered: tag === "ol",
            index: idx++,
            runs: collectRuns(li, {}),
          });
        });
        break;
      }
      case "table": {
        const rows: string[][] = [];
        el.querySelectorAll("tr").forEach((tr) => {
          const cells: string[] = [];
          tr.querySelectorAll("td, th").forEach((cell) => cells.push((cell.textContent || "").trim()));
          rows.push(cells);
        });
        blocks.push({ type: "table", rows });
        break;
      }
      case "p":
      case "div": {
        // The "checklist" toolbar button inserts a <div> with a real
        // checkbox <input> + <span> label -- detect that shape here.
        const checkbox = el.querySelector(":scope > input[type='checkbox']");
        if (checkbox) {
          const label = el.querySelector(":scope > span")?.textContent || el.textContent || "";
          blocks.push({
            type: "checklist-item",
            checked: (checkbox as HTMLInputElement).checked,
            text: label.trim(),
          });
          break;
        }
        const runs = collectRuns(el, {});
        if (runs.some((r) => r.text.trim())) blocks.push({ type: "paragraph", runs });
        break;
      }
      default: {
        const runs = collectRuns(el, {});
        if (runs.some((r) => r.text.trim())) blocks.push({ type: "paragraph", runs });
      }
    }
  });

  if (blocks.length === 0) {
    const text = stripHtml(html).trim();
    if (text) blocks.push({ type: "paragraph", runs: [{ text }] });
  }

  return blocks;
}

function downloadBlob(filename: string, blob: Blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function safeFileName(title: string): string {
  return (title.trim() || "document").replace(/[\\/:*?"<>|]+/g, "").replace(/\s+/g, "_");
}

/* ---------- Markdown ---------- */
function runsToMarkdown(runs: ExportRun[]): string {
  return runs
    .map((r) => {
      let t = r.text;
      if (!t.trim()) return t;
      if (r.bold) t = `**${t}**`;
      if (r.italic) t = `*${t}*`;
      if (r.strike) t = `~~${t}~~`;
      if (r.underline) t = `<u>${t}</u>`; // Markdown has no native underline syntax
      return t;
    })
    .join("");
}

function blocksToMarkdown(blocks: ExportBlock[]): string {
  const lines: string[] = [];
  blocks.forEach((b) => {
    switch (b.type) {
      case "heading":
        lines.push(`### ${b.text}`, "");
        break;
      case "paragraph":
        lines.push(runsToMarkdown(b.runs), "");
        break;
      case "list-item":
        lines.push(`${b.ordered ? `${b.index}.` : "-"} ${runsToMarkdown(b.runs)}`);
        break;
      case "checklist-item":
        lines.push(`- [${b.checked ? "x" : " "}] ${b.text}`);
        break;
      case "quote":
        lines.push(`> ${b.text}`, "");
        break;
      case "code":
        lines.push("```", b.text, "```", "");
        break;
      case "divider":
        lines.push("---", "");
        break;
      case "table":
        if (b.rows.length) {
          lines.push(`| ${b.rows[0].join(" | ")} |`);
          lines.push(`| ${b.rows[0].map(() => "---").join(" | ")} |`);
          b.rows.slice(1).forEach((row) => lines.push(`| ${row.join(" | ")} |`));
          lines.push("");
        }
        break;
    }
  });
  return lines.join("\n");
}

function exportMarkdown(title: string, sections: DocumentSection[]) {
  const body = sections
    .map((s) => `## ${s.title}\n\n${blocksToMarkdown(htmlToBlocks(s.content))}`)
    .join("\n\n");
  const fullText = `# ${title}\n\n${body}\n`;
  downloadBlob(`${safeFileName(title)}.md`, new Blob([fullText], { type: "text/markdown;charset=utf-8" }));
}

/* ---------- PDF (jsPDF) ---------- */
function exportPdf(title: string, sections: DocumentSection[]) {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 48;
  const maxWidth = pageWidth - margin * 2;
  let y = margin;

  const ensureSpace = (need: number) => {
    if (y + need > pageHeight - margin) {
      doc.addPage();
      y = margin;
    }
  };

  // jsPDF can only set ONE font style per text() call, so mixed bold/italic
  // runs are placed word-by-word, wrapping manually at the page margin.
  const writeRuns = (runs: ExportRun[], size: number, extraIndent = 0) => {
    doc.setFontSize(size);
    const lineHeight = size * 1.45;
    let x = margin + extraIndent;
    ensureSpace(lineHeight);
    runs.forEach((run) => {
      run.text.split("\n").forEach((segment, segIndex) => {
        if (segIndex > 0) {
          y += lineHeight;
          ensureSpace(lineHeight);
          x = margin + extraIndent;
        }
        segment.split(/(\s+)/).forEach((word) => {
          if (!word) return;
          doc.setFont("helvetica", run.bold && run.italic ? "bolditalic" : run.bold ? "bold" : run.italic ? "italic" : "normal");
          const wordWidth = doc.getTextWidth(word);
          if (x + wordWidth > margin + maxWidth && word.trim()) {
            y += lineHeight;
            ensureSpace(lineHeight);
            x = margin + extraIndent;
          }
          if (word.trim()) {
            doc.text(word, x, y);
            if (run.underline) doc.line(x, y + 2, x + wordWidth, y + 2);
            if (run.strike) doc.line(x, y - size * 0.3, x + wordWidth, y - size * 0.3);
          }
          x += wordWidth;
        });
      });
    });
    y += lineHeight + 6;
  };

  doc.setFont("helvetica", "bold");
  doc.setFontSize(20);
  ensureSpace(28);
  doc.text(title, margin, y);
  y += 30;

  sections.forEach((section) => {
    ensureSpace(24);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(15);
    doc.text(section.title, margin, y);
    y += 22;

    htmlToBlocks(section.content).forEach((block) => {
      switch (block.type) {
        case "heading":
          ensureSpace(18);
          doc.setFont("helvetica", "bold");
          doc.setFontSize(13);
          doc.text(block.text, margin, y);
          y += 18;
          break;
        case "paragraph":
          writeRuns(block.runs, 11);
          break;
        case "list-item":
          writeRuns([{ text: `${block.ordered ? `${block.index}.` : "•"} ` }, ...block.runs], 11, 12);
          break;
        case "checklist-item":
          writeRuns([{ text: `${block.checked ? "[x]" : "[ ]"} ${block.text}` }], 11, 12);
          break;
        case "quote":
          writeRuns([{ text: block.text, italic: true }], 11, 16);
          break;
        case "code":
          doc.setFont("courier", "normal");
          doc.setFontSize(10);
          block.text.split("\n").forEach((line) => {
            ensureSpace(14);
            doc.text(line, margin + 8, y);
            y += 14;
          });
          y += 8;
          break;
        case "divider":
          ensureSpace(14);
          doc.setDrawColor(200);
          doc.line(margin, y, margin + maxWidth, y);
          y += 16;
          break;
        case "table":
          doc.setFont("helvetica", "normal");
          doc.setFontSize(10);
          block.rows.forEach((row) => {
            ensureSpace(16);
            doc.text(row.join("    |    "), margin, y);
            y += 16;
          });
          y += 8;
          break;
      }
    });
    y += 12;
  });

  doc.save(`${safeFileName(title)}.pdf`);
}

/* ---------- DOCX (docx library) ---------- */
function runsToTextRuns(runs: ExportRun[]): TextRun[] {
  return runs.map(
    (r) =>
      new TextRun({
        text: r.text,
        bold: r.bold,
        italics: r.italic,
        strike: r.strike,
        underline: r.underline ? {} : undefined,
      })
  );
}

async function exportDocx(title: string, sections: DocumentSection[]) {
  const children: (Paragraph | Table)[] = [
    new Paragraph({ text: title, heading: HeadingLevel.TITLE }),
  ];

  sections.forEach((section) => {
    children.push(
      new Paragraph({ text: section.title, heading: HeadingLevel.HEADING_1, spacing: { before: 240, after: 120 } })
    );

    htmlToBlocks(section.content).forEach((block) => {
      switch (block.type) {
        case "heading":
          children.push(new Paragraph({ text: block.text, heading: HeadingLevel.HEADING_2 }));
          break;
        case "paragraph":
          children.push(new Paragraph({ children: runsToTextRuns(block.runs) }));
          break;
        case "list-item":
          children.push(
            new Paragraph({
              children: runsToTextRuns(block.runs),
              bullet: block.ordered ? undefined : { level: 0 },
              numbering: block.ordered ? { reference: "export-numbering", level: 0 } : undefined,
            })
          );
          break;
        case "checklist-item":
          children.push(
            new Paragraph({ children: [new TextRun({ text: `${block.checked ? "☑" : "☐"} ${block.text}` })] })
          );
          break;
        case "quote":
          children.push(
            new Paragraph({
              children: [new TextRun({ text: block.text, italics: true })],
              indent: { left: 360 },
            })
          );
          break;
        case "code":
          block.text.split("\n").forEach((line) => {
            children.push(new Paragraph({ children: [new TextRun({ text: line, font: "Courier New" })] }));
          });
          break;
        case "divider":
          children.push(new Paragraph({ text: "―――――――――――――――――", alignment: AlignmentType.CENTER }));
          break;
        case "table":
          if (block.rows.length) {
            children.push(
              new Table({
                width: { size: 100, type: WidthType.PERCENTAGE },
                rows: block.rows.map(
                  (row, rowIndex) =>
                    new TableRow({
                      children: row.map(
                        (cell) =>
                          new TableCell({
                            children: [new Paragraph({ children: [new TextRun({ text: cell, bold: rowIndex === 0 })] })],
                          })
                      ),
                    })
                ),
              })
            );
          }
          break;
      }
    });
  });

  const doc = new Document({
    numbering: {
      config: [
        {
          reference: "export-numbering",
          levels: [{ level: 0, format: "decimal", text: "%1.", alignment: AlignmentType.START }],
        },
      ],
    },
    sections: [{ children }],
  });

  const blob = await Packer.toBlob(doc);
  downloadBlob(`${safeFileName(title)}.docx`, blob);
}

/* Static HTML snippets inserted by the "insert" toolbar group. */
const TABLE_HTML =
  '<table style="border-collapse:collapse;width:100%;margin:8px 0;font-size:14px;"><tbody>' +
  '<tr><td style="border:1px solid #cbd5e1;padding:6px 10px;font-weight:600;background:#f8fafc;">Header 1</td>' +
  '<td style="border:1px solid #cbd5e1;padding:6px 10px;font-weight:600;background:#f8fafc;">Header 2</td></tr>' +
  '<tr><td style="border:1px solid #cbd5e1;padding:6px 10px;">Cell 1</td>' +
  '<td style="border:1px solid #cbd5e1;padding:6px 10px;">Cell 2</td></tr>' +
  "</tbody></table><p><br></p>";

const DIVIDER_HTML = '<hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0;" />';

const QUOTE_HTML =
  '<blockquote style="border-left:3px solid #cbd5e1;margin:8px 0;padding:4px 14px;color:#475569;font-style:italic;">Quote</blockquote>';

const CODE_HTML =
  '<pre style="background:#0f172a;color:#e2e8f0;padding:12px;border-radius:8px;overflow-x:auto;' +
  'font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;"><code>code</code></pre><p><br></p>';

const CHECKLIST_HTML =
  '<div style="display:flex;align-items:center;gap:8px;margin:4px 0;">' +
  '<input type="checkbox" style="width:16px;height:16px;flex:none;" /><span>New task</span></div>';

// execCommand names used to reflect toolbar "active" state (bold, italic, ...)
const STATE_COMMANDS: Record<string, string> = {
  bold: "bold",
  italic: "italic",
  underline: "underline",
  strikethrough: "strikeThrough",
  list: "insertUnorderedList",
  "list-ordered": "insertOrderedList",
};

const AUTOSAVE_STORAGE_KEY = "clausio:document-editor:autosave-enabled";

/* ---------- Initial mock content (fallback, only used when the user has
   no active document yet -- it is then saved for real, not just displayed) ---------- */
const INITIAL_TITLE = "E-Commerce Mobile App - Project Specification";

const INITIAL_SECTIONS: DocumentSection[] = [
  {
    id: "1",
    title: "Project Overview",
    content:
      "This project involves the development of a comprehensive e-commerce mobile application for TechStart Inc. The application will provide a seamless shopping experience with advanced features including user authentication, product catalog, shopping cart, payment integration, and order management.",
    type: "heading1",
    align: "left",
  },
  {
    id: "2",
    title: "Objectives",
    content:
      "1. Create a user-friendly mobile shopping experience<br>2. Implement secure payment processing<br>3. Enable real-time inventory management<br>4. Provide personalized product recommendations<br>5. Ensure scalability for future growth",
    type: "heading2",
    align: "left",
  },
  {
    id: "3",
    title: "Project Scope",
    content:
      "The project scope includes the development of both iOS and Android applications, a robust backend API, admin dashboard for content management, and integration with third-party services including payment gateways and shipping providers.",
    type: "heading2",
    align: "left",
  },
  {
    id: "4",
    title: "Business Requirements",
    content:
      "- Target market: E-commerce businesses with 100+ daily orders<br>- Revenue model: Subscription-based with transaction fees<br>- User acquisition: Digital marketing and partnerships<br>- Key metrics: Daily active users, conversion rate, average order value",
    type: "heading2",
    align: "left",
  },
  {
    id: "5",
    title: "Functional Requirements",
    content:
      "- User registration and authentication<br>- Product browsing and search<br>- Shopping cart and wishlist<br>- Secure checkout process<br>- Order tracking<br>- Push notifications<br>- User reviews and ratings<br>- Social media integration",
    type: "heading2",
    align: "left",
  },
  {
    id: "6",
    title: "Technical Requirements",
    content:
      "- React Native for mobile development<br>- Node.js backend with Express<br>- PostgreSQL database<br>- Redis for caching<br>- AWS cloud infrastructure<br>- Stripe payment integration<br>- Firebase for push notifications",
    type: "heading2",
    align: "left",
  },
  {
    id: "7",
    title: "Timeline",
    content:
      "Phase 1: Planning & Design (2 weeks)<br>Phase 2: Core Development (6 weeks)<br>Phase 3: Testing & QA (2 weeks)<br>Phase 4: Deployment & Launch (1 week)<br>Total: 11 weeks",
    type: "heading2",
    align: "left",
  },
  {
    id: "8",
    title: "Budget",
    content:
      "Development: $45,000 - $55,000<br>Design: $10,000 - $15,000<br>Project Management: $8,000 - $12,000<br>Testing & QA: $5,000 - $8,000<br>Total Estimated Budget: $68,000 - $90,000",
    type: "heading2",
    align: "left",
  },
  {
    id: "9",
    title: "Deliverables",
    content:
      "1. Complete source code<br>2. Technical documentation<br>3. User manual<br>4. API documentation<br>5. Database schema<br>6. Deployment scripts<br>7. Testing reports<br>8. Training materials",
    type: "heading2",
    align: "left",
  },
  {
    id: "10",
    title: "Risks",
    content:
      "- Technical complexity of real-time inventory sync<br>- Third-party API dependencies<br>- User adoption rate uncertainty<br>- Security and data privacy compliance<br>- Timeline pressure during peak seasons",
    type: "heading2",
    align: "left",
  },
  {
    id: "11",
    title: "Acceptance Criteria",
    content:
      "- App successfully launched on App Store and Play Store<br>- 99.9% uptime during first month<br>- Average load time under 2 seconds<br>- 4.5+ star rating after 1000 reviews<br>- 30% conversion rate on product pages<br>- Secure payment processing with PCI compliance",
    type: "heading2",
    align: "left",
  },
];

/* ---------- Main Component ---------- */
const DocumentEditor: React.FC = () => {
  const navigate = useNavigate();
  const { activeContract, isLoading, isMockMode, setActiveContract, updateActiveContract } = useEditor();
  const { projects } = useData();

  const [documentTitle, setDocumentTitle] = useState(INITIAL_TITLE);
  const [sections, setSections] = useState<DocumentSection[]>([]);
  const [initialized, setInitialized] = useState(false);
  const hasInitializedRef = useRef(false);

  // History for Undo / Redo -- successive snapshots of `sections`
  const [history, setHistory] = useState<DocumentSection[][]>([]);
  const [historyIndex, setHistoryIndex] = useState(0);

  const [saveStatus, setSaveStatus] = useState<"saved" | "saving" | "unsaved">("saved");
  const [saveError, setSaveError] = useState<string | null>(null);
  const [lastSavedAt, setLastSavedAt] = useState<Date | null>(null);
  // Ticks once a minute purely to force a re-render so "Last Updated: X
  // minutes ago" stays fresh while the page is left open without edits.
  const [, setRelativeTimeTick] = useState(0);
  useEffect(() => {
    const interval = setInterval(() => setRelativeTimeTick((t) => t + 1), 60000);
    return () => clearInterval(interval);
  }, []);
  const [dirtyTick, setDirtyTick] = useState(0);

  // Auto-save toggle -- persisted locally, ON by default.
  const [autoSaveEnabled, setAutoSaveEnabled] = useState<boolean>(() => {
    try {
      const stored = localStorage.getItem(AUTOSAVE_STORAGE_KEY);
      return stored === null ? true : stored === "true";
    } catch {
      return true;
    }
  });

  const [wordCount, setWordCount] = useState(0);
  const [charCount, setCharCount] = useState(0);
  const [editingTitle, setEditingTitle] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [selectionTick, setSelectionTick] = useState(0);

  // Currently focused section (to know which contentEditable to apply bold/italic/align... to)
  const [focusedSectionId, setFocusedSectionId] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const documentRef = useRef<HTMLDivElement>(null);
  const sectionContainerRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const contentRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageSectionIdRef = useRef<string | null>(null);
  const imageRangeRef = useRef<Range | null>(null);

  /* ---------- Load the real active document on mount ---------- */
  useEffect(() => {
    if (isLoading || hasInitializedRef.current) return;
    hasInitializedRef.current = true;

    if (activeContract) {
      const loadedSections = activeContract.sections?.length ? activeContract.sections : INITIAL_SECTIONS;
      setDocumentTitle(activeContract.title || INITIAL_TITLE);
      setSections(loadedSections);
      setHistory([loadedSections]);
      setHistoryIndex(0);
      setFocusedSectionId(loadedSections[0]?.id ?? null);
      // Real last-saved time from the server (apps/editor ActiveDraft.updated_at),
      // not a placeholder -- so "Last Updated" is correct even before this
      // session makes its own first save.
      if (activeContract.updatedAt) setLastSavedAt(new Date(activeContract.updatedAt));
    } else {
      // Brand new user / no draft yet on the server: seed a real document
      // (not just a client-side illusion -- it gets saved immediately so
      // "Save" and auto-save both have something real to act on right away).
      setDocumentTitle(INITIAL_TITLE);
      setSections(INITIAL_SECTIONS);
      setHistory([INITIAL_SECTIONS]);
      setHistoryIndex(0);
      setFocusedSectionId(INITIAL_SECTIONS[0]?.id ?? null);
      void setActiveContract({
        title: INITIAL_TITLE,
        sections: INITIAL_SECTIONS,
        language: "English",
        source: "manual",
        createdAt: new Date().toISOString(),
      });
    }
    setSaveStatus("saved");
    setInitialized(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading, activeContract]);

  // Update word/character count from the *text* content (HTML stripped)
  useEffect(() => {
    const text = sections.map((s) => stripHtml(s.content)).join(" ");
    const words = text.split(/\s+/).filter((w) => w.length > 0);
    setWordCount(words.length);
    setCharCount(text.length);
  }, [sections]);

  // Live-refresh toolbar "active" state (bold/italic/...) as the selection moves.
  useEffect(() => {
    const handler = () => {
      const active = document.activeElement;
      const isOurs = Object.values(contentRefs.current).some((el) => el === active);
      if (isOurs) setSelectionTick((t) => t + 1);
    };
    document.addEventListener("selectionchange", handler);
    return () => document.removeEventListener("selectionchange", handler);
  }, []);

  /* ---------- Real save (manual + auto-save both go through this) ---------- */
  const performSave = async () => {
    setSaveStatus("saving");
    setSaveError(null);
    try {
      await updateActiveContract({ title: documentTitle, sections });
      setSaveStatus("saved");
      setLastSavedAt(new Date());
    } catch (err) {
      console.error("Document save failed:", err);
      setSaveStatus("unsaved");
      setSaveError("Save failed. Check your connection and try again.");
    }
  };

  // Auto-save: debounce 1.5s after the last edit, only while the toggle is ON.
  useEffect(() => {
    if (dirtyTick === 0) return;
    if (!autoSaveEnabled) return;
    const timer = setTimeout(() => {
      void performSave();
    }, 1500);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dirtyTick, autoSaveEnabled]);

  const toggleAutoSave = () => {
    setAutoSaveEnabled((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(AUTOSAVE_STORAGE_KEY, String(next));
      } catch {
        /* localStorage may be unavailable (private mode, quota) -- non-fatal */
      }
      return next;
    });
  };

  /* ---------- Section state mutation (feeds undo/redo + auto-save) ---------- */
  const commitSections = (newSections: DocumentSection[]) => {
    setSections(newSections);
    setHistory((prev) => [...prev.slice(0, historyIndex + 1), newSections]);
    setHistoryIndex((idx) => idx + 1);
    setSaveStatus("unsaved");
    setDirtyTick((t) => t + 1);
  };

  const updateTitle = (newTitle: string) => {
    setDocumentTitle(newTitle);
    setSaveStatus("unsaved");
    setDirtyTick((t) => t + 1);
  };

  // Handle rich content change for a section (called after every edit / execCommand)
  const handleContentChange = (id: string, newHtml: string) => {
    commitSections(sections.map((s) => (s.id === id ? { ...s, content: newHtml } : s)));
  };

  // Handle title change for a section
  const handleSectionTitleChange = (id: string, newTitle: string) => {
    commitSections(sections.map((s) => (s.id === id ? { ...s, title: newTitle } : s)));
  };

  const handleSave = () => {
    void performSave();
  };

  /* ---------- Undo / Redo (also re-syncs the contentEditable DOM, since
     this changes state from *outside* the user's live typing) ---------- */
  const applyHistoryPoint = (newSections: DocumentSection[]) => {
    setSections(newSections);
    setSaveStatus("unsaved");
    setDirtyTick((t) => t + 1);
    requestAnimationFrame(() => {
      newSections.forEach((s) => {
        const el = contentRefs.current[s.id];
        if (el && el.innerHTML !== s.content) el.innerHTML = s.content || "";
      });
    });
  };

  const handleUndo = () => {
    if (historyIndex <= 0) return;
    const newIndex = historyIndex - 1;
    applyHistoryPoint(history[newIndex]);
    setHistoryIndex(newIndex);
  };

  const handleRedo = () => {
    if (historyIndex >= history.length - 1) return;
    const newIndex = historyIndex + 1;
    applyHistoryPoint(history[newIndex]);
    setHistoryIndex(newIndex);
  };

  /* ---------- Helpers to act on the currently focused section (real WYSIWYG) ---------- */
  const getFocusedSection = (): DocumentSection | null => {
    if (!focusedSectionId) return null;
    return sections.find((s) => s.id === focusedSectionId) ?? null;
  };

  const isCmdActive = (cmd: string): boolean => {
    try {
      return document.queryCommandState(cmd);
    } catch {
      return false;
    }
  };

  // Bold / italic / underline / strikethrough / bullet & numbered lists --
  // real formatting applied to the live contentEditable, not markdown text.
  const applyRichCommand = (cmd: string) => {
    const el = focusedSectionId ? contentRefs.current[focusedSectionId] : null;
    if (!focusedSectionId || !el) {
      window.alert("Click inside a section first, then select some text to format.");
      return;
    }
    el.focus();
    document.execCommand(cmd, false);
    handleContentChange(focusedSectionId, el.innerHTML);
    setSelectionTick((t) => t + 1);
  };

  // Alignment -- both a real execCommand AND a section.align fallback, so
  // the alignment reliably survives even where execCommand's block-wrapping
  // behavior differs across browsers.
  const applyAlign = (align: SectionAlign, cmd: string) => {
    const el = focusedSectionId ? contentRefs.current[focusedSectionId] : null;
    if (!focusedSectionId || !el) {
      window.alert("Click inside a section first to choose its alignment.");
      return;
    }
    el.focus();
    document.execCommand(cmd, false);
    const newHtml = el.innerHTML;
    commitSections(sections.map((s) => (s.id === focusedSectionId ? { ...s, content: newHtml, align } : s)));
  };

  // Insert raw HTML (tables, dividers, quotes, code blocks, checklists) at the cursor.
  const insertHtmlAtCursor = (html: string) => {
    const el = focusedSectionId ? contentRefs.current[focusedSectionId] : null;
    if (!focusedSectionId || !el) {
      window.alert("Click inside a section first to place your cursor.");
      return;
    }
    el.focus();
    document.execCommand("insertHTML", false, html);
    handleContentChange(focusedSectionId, el.innerHTML);
  };

  const promptLink = () => {
    const el = focusedSectionId ? contentRefs.current[focusedSectionId] : null;
    if (!focusedSectionId || !el) {
      window.alert("Click inside a section first to insert a link.");
      return;
    }
    const url = window.prompt("Link address (https://...):", "https://");
    if (!url || !url.trim()) return;
    el.focus();
    const sel = window.getSelection();
    if (sel && sel.toString().length > 0) {
      document.execCommand("createLink", false, url.trim());
    } else {
      document.execCommand(
        "insertHTML",
        false,
        `<a href="${escapeHtml(url.trim())}" target="_blank" rel="noopener noreferrer">${escapeHtml(url.trim())}</a>`
      );
    }
    handleContentChange(focusedSectionId, el.innerHTML);
  };

  /* ---------- Real image insertion: pick a file -> upload -> insert <img> ---------- */
  const triggerImageInsert = () => {
    const el = focusedSectionId ? contentRefs.current[focusedSectionId] : null;
    if (!focusedSectionId || !el) {
      window.alert("Click inside a section first, to place where the image should go.");
      return;
    }
    el.focus();
    const sel = window.getSelection();
    imageRangeRef.current = sel && sel.rangeCount > 0 ? sel.getRangeAt(0).cloneRange() : null;
    imageSectionIdRef.current = focusedSectionId;
    fileInputRef.current?.click();
  };

  const onImageFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-selecting the same file later
    const sectionId = imageSectionIdRef.current;
    if (!file || !sectionId) return;
    const el = contentRefs.current[sectionId];
    if (!el) return;

    setUploadingImage(true);
    try {
      // In mock mode there's no backend to upload to -- embed the image
      // directly as a data URL instead, so the feature stays fully real
      // and working locally. In real mode, upload for a permanent URL.
      const url = isMockMode ? await readFileAsDataUrl(file) : (await editorApi.uploadImage(file)).url;

      el.focus();
      const sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        if (imageRangeRef.current) sel.addRange(imageRangeRef.current);
      }
      document.execCommand("insertImage", false, url);
      handleContentChange(sectionId, el.innerHTML);
    } catch (err) {
      console.error("Image upload failed:", err);
      window.alert("Image upload failed. Please try again.");
    } finally {
      setUploadingImage(false);
    }
  };

  /* ---------- Search ---------- */
  const handleSearch = () => {
    const term = window.prompt("Search in document:");
    if (!term || !term.trim()) return;
    const lower = term.trim().toLowerCase();
    const match = sections.find(
      (s) => s.title.toLowerCase().includes(lower) || stripHtml(s.content).toLowerCase().includes(lower)
    );
    if (!match) {
      window.alert(`No results found for "${term}".`);
      return;
    }
    const container = sectionContainerRefs.current[match.id];
    if (container) {
      container.scrollIntoView({ behavior: "smooth", block: "center" });
      container.style.boxShadow = `0 0 0 2px ${COLORS.primary}`;
      setTimeout(() => {
        container.style.boxShadow = "";
      }, 1500);
    }
  };

  /* ---------- Toolbar actions ---------- */
  const TOOLBAR_ACTIONS: Record<string, () => void> = {
    undo: handleUndo,
    redo: handleRedo,
    bold: () => applyRichCommand("bold"),
    italic: () => applyRichCommand("italic"),
    underline: () => applyRichCommand("underline"),
    strikethrough: () => applyRichCommand("strikeThrough"),
    "align-left": () => applyAlign("left", "justifyLeft"),
    "align-center": () => applyAlign("center", "justifyCenter"),
    "align-right": () => applyAlign("right", "justifyRight"),
    "align-justify": () => applyAlign("justify", "justifyFull"),
    list: () => applyRichCommand("insertUnorderedList"),
    "list-ordered": () => applyRichCommand("insertOrderedList"),
    checklist: () => insertHtmlAtCursor(CHECKLIST_HTML),
    table: () => insertHtmlAtCursor(TABLE_HTML),
    image: () => triggerImageInsert(),
    link: () => promptLink(),
    code: () => insertHtmlAtCursor(CODE_HTML),
    quote: () => insertHtmlAtCursor(QUOTE_HTML),
    divider: () => insertHtmlAtCursor(DIVIDER_HTML),
    search: handleSearch,
    fullscreen: () => setIsFullscreen((v) => !v),
  };

  // Real export: PDF (jsPDF), DOCX (docx package) and Markdown all render
  // from the same parsed block model (see htmlToBlocks above), so every
  // format reflects the actual formatted content -- not a plain-text dump.
  const handleExport = async (format: "pdf" | "docx" | "markdown") => {
    try {
      if (format === "markdown") {
        exportMarkdown(documentTitle, sections);
      } else if (format === "pdf") {
        exportPdf(documentTitle, sections);
      } else {
        await exportDocx(documentTitle, sections);
      }
    } catch (err) {
      console.error(`${format} export failed:`, err);
      window.alert(`The ${format.toUpperCase()} export failed. Please try again.`);
    }
  };

  // Toolbar groups
  const toolbarGroups = [
    {
      id: "history",
      buttons: [
        { id: "undo", icon: <IconUndo />, label: "Undo" },
        { id: "redo", icon: <IconRedo />, label: "Redo" },
      ],
    },
    {
      id: "formatting",
      buttons: [
        { id: "bold", icon: <IconBold />, label: "Bold" },
        { id: "italic", icon: <IconItalic />, label: "Italic" },
        { id: "underline", icon: <IconUnderline />, label: "Underline" },
        { id: "strikethrough", icon: <IconStrikethrough />, label: "Strikethrough" },
      ],
    },
    {
      id: "alignment",
      buttons: [
        { id: "align-left", icon: <IconAlignLeft />, label: "Align Left" },
        { id: "align-center", icon: <IconAlignCenter />, label: "Align Center" },
        { id: "align-right", icon: <IconAlignRight />, label: "Align Right" },
        { id: "align-justify", icon: <IconAlignJustify />, label: "Justify" },
      ],
    },
    {
      id: "lists",
      buttons: [
        { id: "list", icon: <IconList />, label: "Bullet List" },
        { id: "list-ordered", icon: <IconListOrdered />, label: "Numbered List" },
        { id: "checklist", icon: <IconChecklist />, label: "Checklist" },
      ],
    },
    {
      id: "insert",
      buttons: [
        { id: "table", icon: <IconTable />, label: "Table" },
        { id: "image", icon: <IconImage />, label: uploadingImage ? "Uploading..." : "Image" },
        { id: "link", icon: <IconLink />, label: "Link" },
        { id: "code", icon: <IconCode />, label: "Code Block" },
        { id: "quote", icon: <IconQuote />, label: "Quote" },
        { id: "divider", icon: <IconDivider />, label: "Divider" },
      ],
    },
    {
      id: "view",
      buttons: [
        { id: "search", icon: <IconSearch />, label: "Search" },
        { id: "fullscreen", icon: isFullscreen ? <IconMinimize /> : <IconFullscreen />, label: isFullscreen ? "Exit Full Screen" : "Full Screen" },
      ],
    },
  ];

  if (!initialized) {
    return (
      <DashboardLayout active="documents">
        <div className="flex items-center justify-center py-24" style={{ color: COLORS.textMuted }}>
          Loading your document...
        </div>
      </DashboardLayout>
    );
  }

  return (
    // NOTE: "documents" must be added to the `SidebarPage` union type in
    // ../layouts/Dashboardlayout.tsx, otherwise TypeScript will reject this value.
    // See chat explanation for the two possible fixes.
    <DashboardLayout active="documents">
      <style>{`
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(12px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }

        .fade-in {
          animation: fadeInUp 0.4s ease-out both;
        }

        .cursive-title {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          letter-spacing: 0.02em;
        }

        .toolbar-btn {
          padding: 6px 8px;
          border-radius: 6px;
          transition: all 0.15s ease;
          cursor: pointer;
          border: none;
          background: transparent;
          color: #475569;
          display: flex;
          align-items: center;
          justify-content: center;
          min-width: 32px;
          height: 32px;
        }
        .toolbar-btn:hover {
          background: #f1f5f9;
          color: #1e293b;
        }
        .toolbar-btn.active {
          background: ${COLORS.primary}15;
          color: ${COLORS.primary};
        }
        .toolbar-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .toolbar-divider {
          width: 1px;
          height: 28px;
          background: #e2e8f0;
        }

        .document-section {
          transition: all 0.2s ease;
        }
        .document-section:hover {
          background: #fafbfc;
          border-radius: 8px;
        }
        .document-section:focus-within {
          background: #f8fafc;
          border-radius: 8px;
          box-shadow: 0 0 0 2px ${COLORS.primary}20;
        }

        .section-title-input {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-weight: 600;
          border: none;
          background: transparent;
          width: 100%;
          outline: none;
          color: #0f172a;
          padding: 4px 0;
          transition: all 0.2s ease;
        }
        .section-title-input:focus {
          background: white;
          border-radius: 4px;
          padding: 4px 8px;
          box-shadow: 0 0 0 2px ${COLORS.primary}20;
        }

        .section-content-textarea {
          border: none;
          background: transparent;
          width: 100%;
          outline: none;
          color: #334155;
          font-size: 14px;
          line-height: 1.8;
          padding: 4px 0;
          font-family: inherit;
          transition: all 0.2s ease;
          min-height: 28px;
        }
        .section-content-textarea:focus {
          background: white;
          border-radius: 4px;
          padding: 4px 8px;
          box-shadow: 0 0 0 2px ${COLORS.primary}20;
        }

        /* Real WYSIWYG content -- true bold/italic/lists/images/tables/links,
           rendered for real instead of raw markdown text. */
        .rich-content:empty:before {
          content: attr(data-placeholder);
          color: #94a3b8;
          pointer-events: none;
        }
        .rich-content img {
          max-width: 100%;
          border-radius: 6px;
          margin: 8px 0;
          display: block;
        }
        .rich-content a {
          color: ${COLORS.primary};
          text-decoration: underline;
        }
        .rich-content table {
          max-width: 100%;
        }
        .rich-content ul, .rich-content ol {
          padding-left: 22px;
          margin: 6px 0;
        }

        .save-indicator {
          font-size: 12px;
          color: #94a3b8;
          display: flex;
          align-items: center;
          gap: 6px;
        }
        .save-indicator.saving { color: ${COLORS.primary}; }
        .save-indicator.saved { color: #166534; }
        .save-indicator.unsaved { color: #dc2626; }

        .status-badge {
          padding: 4px 12px;
          border-radius: 20px;
          font-size: 11px;
          font-weight: 500;
        }
        .status-badge.draft { background: #f1f5f9; color: #64748b; }
        .status-badge.edited { background: #fef3c7; color: #92400e; }
        .status-badge.saved { background: #dcfce7; color: #166534; }

        .sidebar-info-item {
          display: flex;
          justify-content: space-between;
          padding: 8px 0;
          border-bottom: 1px solid #f1f5f9;
        }
        .sidebar-info-item:last-child {
          border-bottom: none;
        }

        .action-btn {
          padding: 8px 16px;
          border-radius: 10px;
          border: 1px solid #e2e8f0;
          background: white;
          color: #334155;
          font-size: 13px;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .action-btn:hover {
          border-color: ${COLORS.primary};
          color: ${COLORS.primary};
          background: ${COLORS.primary}05;
        }
        .action-btn.primary {
          background: ${COLORS.primary};
          color: white;
          border: none;
        }
        .action-btn.primary:hover {
          background: ${COLORS.dark};
          transform: translateY(-1px);
          box-shadow: 0 4px 16px ${COLORS.primary}30;
        }

        .editor-fullscreen {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          z-index: 1000;
          background: white;
          padding: 24px;
          overflow-y: auto;
        }

        /* Auto-save toggle switch */
        .autosave-switch {
          width: 34px;
          height: 20px;
          border-radius: 999px;
          border: none;
          background: #cbd5e1;
          position: relative;
          cursor: pointer;
          transition: background 0.2s ease;
          flex: none;
          padding: 0;
        }
        .autosave-switch[data-on="true"] {
          background: ${COLORS.primary};
        }
        .autosave-switch-knob {
          position: absolute;
          top: 2px;
          left: 2px;
          width: 16px;
          height: 16px;
          border-radius: 50%;
          background: white;
          transition: transform 0.2s ease;
          box-shadow: 0 1px 2px rgba(0,0,0,0.25);
        }
        .autosave-switch[data-on="true"] .autosave-switch-knob {
          transform: translateX(14px);
        }
      `}</style>

      {/* Hidden file input for the "Insert image" toolbar button */}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/png,image/jpeg,image/gif,image/webp,image/svg+xml"
        style={{ display: "none" }}
        onChange={onImageFileChange}
      />

      {/* Page banner */}
      <PageBanner
        badgeIcon={<IconDocEditor />}
        badgeLabel="DOCUMENT EDITOR"
        title="Document Editor"
        subtitle="Review, edit, and finalize your AI-generated project specification."
        action={
          <div className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-4 text-sm w-full sm:w-auto">
            <div className="flex items-center gap-2 flex-wrap">
              <select
                value={activeContract?.projectId || ""}
                onChange={(e) => {
                  const projectId = e.target.value || undefined;
                  const selected = projects.find((p) => p.id === projectId);
                  void updateActiveContract({
                    projectId,
                    projectName: selected?.name ?? activeContract?.projectName,
                    clientName: selected?.clientName ?? activeContract?.clientName,
                  });
                }}
                className="text-sm font-medium rounded-lg border px-2.5 py-1.5 bg-white outline-none max-w-full"
                style={{ borderColor: "#E5E9EC", color: COLORS.dark, maxWidth: 220 }}
                title="Which project this draft is for"
              >
                <option value="">No project linked</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} — {p.clientName}
                  </option>
                ))}
              </select>
              <span className="status-badge draft whitespace-nowrap">
                {activeContract?.source === "ai-generated" ? "AI Draft" : "Draft"}
              </span>
            </div>
            <span className={`save-indicator ${saveStatus} whitespace-nowrap`}>
              {saveStatus === "saved" && (
                <>
                  <IconCheck />
                  Saved Successfully
                </>
              )}
              {saveStatus === "saving" && "Saving..."}
              {saveStatus === "unsaved" && (autoSaveEnabled ? "Unsaved changes" : "Unsaved changes (auto-save off)")}
            </span>
            {saveError && <span style={{ color: "#dc2626" }}>{saveError}</span>}
          </div>
        }
      />

      {/* Main content */}
      <div className="grid lg:grid-cols-4 gap-6 fade-in">
        {/* Document area - 3/4 width */}
        <div className="lg:col-span-3 min-w-0">
          <div
            className={`bg-white rounded-[18px] shadow-lg overflow-hidden ${isFullscreen ? "editor-fullscreen" : ""}`}
            style={{ boxShadow: "0 8px 40px rgba(0,0,0,0.06)" }}
          >
            {/* Document title */}
            <div className="px-4 sm:px-6 py-4 border-b" style={{ borderColor: "#f1f5f9" }}>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                {editingTitle ? (
                  <input
                    type="text"
                    value={documentTitle}
                    onChange={(e) => updateTitle(e.target.value)}
                    onBlur={() => setEditingTitle(false)}
                    onKeyDown={(e) => e.key === "Enter" && setEditingTitle(false)}
                    className="text-lg font-semibold outline-none bg-transparent border-b-2 border-[#4F84A9] px-2 py-1 break-words"
                    style={{ color: COLORS.dark }}
                    autoFocus
                  />
                ) : (
                  <h2
                    className="text-lg font-semibold cursor-pointer hover:bg-[#f1f5f9] px-2 py-1 rounded transition-colors break-words"
                    style={{ color: COLORS.dark }}
                    onClick={() => setEditingTitle(true)}
                  >
                    {documentTitle}
                  </h2>
                )}
                <div className="flex items-center gap-3 shrink-0">
                  <span className="text-xs" style={{ color: COLORS.textMuted }}>
                    {lastSavedAt ? `Last saved: ${lastSavedAt.toLocaleTimeString("en-US")}` : "Not saved yet"}
                  </span>
                  <button
                    onClick={handleSave}
                    className="px-4 py-1.5 rounded-lg text-white text-xs font-medium transition-all hover:scale-[1.02] flex items-center gap-1.5"
                    style={{ background: COLORS.primary }}
                  >
                    <IconSave /> Save
                  </button>
                  {isFullscreen && (
                    <button
                      onClick={() => setIsFullscreen(false)}
                      className="px-3 py-1.5 rounded-lg text-xs font-medium border transition-all hover:bg-[#f1f5f9]"
                      style={{ borderColor: "#e2e8f0", color: COLORS.textMuted }}
                    >
                      Exit Full Screen
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* Toolbar */}
            <div className="px-4 py-3 border-b overflow-x-auto" style={{ borderColor: "#f1f5f9" }}>
              <div className="flex items-center gap-1 min-w-max">
                {toolbarGroups.map((group, idx) => (
                  <React.Fragment key={group.id}>
                    {idx > 0 && <div className="toolbar-divider" />}
                    <div className="flex items-center gap-0.5">
                      {group.buttons.map((btn) => {
                        const focused = getFocusedSection();
                        const isAlignBtn = btn.id.startsWith("align-");
                        // eslint-disable-next-line @typescript-eslint/no-unused-expressions
                        selectionTick; // read to keep this block reactive to live selection changes
                        const isActive =
                          btn.id === "fullscreen"
                            ? isFullscreen
                            : isAlignBtn && focused
                              ? focused.align === btn.id.replace("align-", "")
                              : STATE_COMMANDS[btn.id]
                                ? isCmdActive(STATE_COMMANDS[btn.id])
                                : false;
                        return (
                          <button
                            key={btn.id}
                            type="button"
                            disabled={btn.id === "image" && uploadingImage}
                            onMouseDown={(e) => e.preventDefault()}
                            onClick={() => TOOLBAR_ACTIONS[btn.id]?.()}
                            className={`toolbar-btn ${isActive ? "active" : ""}`}
                            title={btn.label}
                          >
                            {btn.icon}
                          </button>
                        );
                      })}
                    </div>
                  </React.Fragment>
                ))}
              </div>
            </div>

            {/* Document sections */}
            <div
              ref={documentRef}
              className="p-4 sm:p-6 max-h-[600px] overflow-y-auto"
              style={{
                background: "white",
                minHeight: "400px",
              }}
            >
              {sections.map((section) => (
                <div
                  key={section.id}
                  ref={(el) => {
                    sectionContainerRefs.current[section.id] = el;
                  }}
                  className="document-section mb-4 p-1"
                >
                  <input
                    type="text"
                    value={section.title}
                    onChange={(e) => handleSectionTitleChange(section.id, e.target.value)}
                    onFocus={() => setFocusedSectionId(section.id)}
                    className="section-title-input font-semibold mb-1"
                    style={{
                      fontSize: section.type === "heading1" ? "24px" : section.type === "heading2" ? "20px" : "16px",
                    }}
                    placeholder="Section title"
                  />
                  <div
                    ref={(el) => {
                      contentRefs.current[section.id] = el;
                      if (el && !el.dataset.initialized) {
                        el.innerHTML = section.content || "";
                        el.dataset.initialized = "true";
                      }
                    }}
                    contentEditable
                    suppressContentEditableWarning
                    data-placeholder="Write your content here..."
                    className="section-content-textarea rich-content"
                    style={{ textAlign: section.align }}
                    onFocus={() => setFocusedSectionId(section.id)}
                    onInput={(e) => handleContentChange(section.id, (e.currentTarget as HTMLDivElement).innerHTML)}
                    onKeyUp={() => setSelectionTick((t) => t + 1)}
                    onMouseUp={() => setSelectionTick((t) => t + 1)}
                  />
                </div>
              ))}

              {/* Add section button */}
              <button
                className="w-full py-4 rounded-lg border-2 border-dashed transition-all text-sm"
                style={{ borderColor: "#e2e8f0", color: COLORS.textMuted }}
                onClick={() => {
                  const newSection: DocumentSection = {
                    id: `section-${Date.now()}`,
                    title: "New Section",
                    content: "",
                    type: "heading2",
                    align: "left",
                  };
                  commitSections([...sections, newSection]);
                  setFocusedSectionId(newSection.id);
                }}
              >
                + Add Section
              </button>
            </div>

            {/* Bottom actions */}
            <div className="px-4 sm:px-6 py-4 border-t flex flex-wrap items-center justify-center sm:justify-between gap-3" style={{ borderColor: "#f1f5f9" }}>
              <button onClick={handleSave} className="action-btn primary px-6 py-2.5">
                <IconSave /> Save Changes
              </button>
              <div className="flex flex-wrap gap-2">
                <button onClick={() => void handleExport("pdf")} className="action-btn">
                  <IconPDF /> PDF
                </button>
                <button onClick={() => void handleExport("docx")} className="action-btn">
                  <IconWord /> DOCX
                </button>
                <button onClick={() => void handleExport("markdown")} className="action-btn">
                  <IconMarkdown /> MD
                </button>
                <button
                  onClick={() => {
                    if (navigator.share) {
                      navigator
                        .share({ title: documentTitle, text: "Check out this project specification." })
                        .catch(() => {
                          /* User cancelled the share -- do nothing */
                        });
                    } else {
                      navigator.clipboard
                        .writeText(window.location.href)
                        .then(() => {
                          window.alert("Link copied to clipboard!");
                        })
                        .catch(() => {
                          // Silently ignore failure (e.g. if the user denies permission)
                        });
                    }
                  }}
                  className="action-btn"
                >
                  <IconShare /> Share
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Right sidebar - 1/4 width */}
        <div className="lg:col-span-1 min-w-0">
          <div className="bg-white rounded-[18px] shadow-lg p-4 sm:p-6 sticky top-24" style={{ boxShadow: "0 8px 40px rgba(0,0,0,0.06)" }}>
            <h4 className="font-semibold mb-4" style={{ color: COLORS.dark }}>
              Document Info
            </h4>

            <div className="space-y-2">
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Source</span>
                <span className="status-badge draft">
                  {activeContract?.source === "ai-generated" ? "AI Generated" : "Manual"}
                </span>
              </div>
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Created</span>
                <span className="font-medium" style={{ color: COLORS.dark }}>
                  {activeContract?.createdAt
                    ? new Date(activeContract.createdAt).toLocaleDateString("en-US", {
                      month: "short",
                      day: "numeric",
                      year: "numeric",
                    })
                    : "—"}
                </span>
              </div>
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Last Updated</span>
                <span className="text-sm" style={{ color: COLORS.dark }}>
                  {lastSavedAt ? formatRelativeTime(lastSavedAt) : "Not saved yet"}
                </span>
              </div>
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Reading Time</span>
                <span className="text-sm" style={{ color: COLORS.dark }}>
                  ~{Math.ceil(wordCount / 200)} min
                </span>
              </div>
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Word Count</span>
                <span className="text-sm font-medium" style={{ color: COLORS.dark }}>
                  {wordCount}
                </span>
              </div>
              <div className="sidebar-info-item">
                <span style={{ color: COLORS.textMuted }}>Character Count</span>
                <span className="text-sm font-medium" style={{ color: COLORS.dark }}>
                  {charCount}
                </span>
              </div>
            </div>

            {/* Auto-save toggle + status */}
            <div className="mt-6 pt-4 border-t" style={{ borderColor: "#f1f5f9" }}>
              <div className="flex items-center justify-between gap-2 text-xs" style={{ color: COLORS.textMuted }}>
                <span className="flex items-center gap-2">
                  <IconClock />
                  Auto-save
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={autoSaveEnabled}
                  data-on={autoSaveEnabled}
                  onClick={toggleAutoSave}
                  className="autosave-switch"
                  title={autoSaveEnabled ? "Turn auto-save off" : "Turn auto-save on"}
                >
                  <span className="autosave-switch-knob" />
                </button>
              </div>
              <div className="mt-2 text-[11px]" style={{ color: COLORS.textMuted }}>
                {autoSaveEnabled
                  ? "Your changes are saved automatically."
                  : 'Manual save only — click "Save" to persist changes.'}
              </div>
              <div className="mt-2 text-xs" style={{ color: COLORS.textMuted }}>
                <span className="inline-flex items-center gap-1">
                  <span
                    className="w-2 h-2 rounded-full inline-block"
                    style={{
                      background: saveStatus === "saved" ? "#22c55e" : saveStatus === "saving" ? COLORS.primary : "#dc2626",
                    }}
                  />
                  {saveStatus === "saved" && "Saved successfully"}
                  {saveStatus === "saving" && "Saving..."}
                  {saveStatus === "unsaved" && "Unsaved changes"}
                </span>
              </div>
            </div>

            {/* Quick actions */}
            <div className="mt-4 pt-4 border-t" style={{ borderColor: "#f1f5f9" }}>
              <button
                onClick={() => navigate("/ai-contract-generator")}
                className="w-full py-2.5 rounded-xl text-sm font-medium transition-all hover:bg-[#f1f5f9] flex items-center justify-center gap-2"
                style={{ color: COLORS.primary }}
              >
                <IconChatBubble /> Ask AI Assistant
              </button>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default DocumentEditor;

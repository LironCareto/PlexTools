/* Portable exact-payload preflight. Load only a reviewed, pinned version. */
(function () {
    "use strict";
    const suffixes = new Set([".log", ".tsv", ".csv", ".jsonl", ".db", ".sqlite", ".sqlite3", ".bak", ".pyc", ".db-wal", ".db-shm", ".sqlite-wal", ".sqlite-shm"]);
    const names = new Set(["config.json", "plextools.json", "mp4-normalizer.json", ".env"]);
    const patterns = [
        /-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----/,
        /\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{30,})\b/,
        /\b(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret)\s*['"]?\s*[:=]\s*['"][^'"\r\n]{8,}['"]/im,
        /(?:\/(?:home|Users)\/[^/\s]+\/|\/volume[0-9]+\/|[A-Z]:[\\/]+Users[\\/]+[^\\/\s]+[\\/])/i
    ];
    function inspect(path, body, rules) {
        if (typeof path !== "string" || typeof body !== "string" || !path ||
            /[\x00-\x1f\x7f]/.test(path) || body.includes("\0")) throw Error("Publication blocked: invalid text");
        const encoded = encodeURIComponent(body);
        if (encoded.replace(/%[0-9A-F]{2}/g, "x").length > 5 * 1024 * 1024)
            throw Error("Publication blocked: oversized content");
        const parts = path.toLowerCase().split("/");
        const name = parts[parts.length - 1];
        const suffix = name.slice(name.lastIndexOf("."));
        if (names.has(name) || (name.startsWith(".env.") && name !== ".env.example") ||
            suffixes.has(suffix) || name.endsWith(".review.json") ||
            parts.some(p => ["logs", "reports", "__pycache__", ".venv"].includes(p)) ||
            /^(?:dryrun|maintenance-|residues-|renames-).*\.txt$/.test(name))
            throw Error("Publication blocked: runtime artifact");
        const text = path + "\n" + body;
        if (patterns.some(p => p.test(text))) throw Error("Publication blocked: sensitive pattern");
        for (const match of text.matchAll(/(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])/g)) {
            const octets = match[0].split(".").map(Number);
            if (octets.every(n => n <= 255) && (octets[0] === 10 ||
                (octets[0] === 172 && octets[1] >= 16 && octets[1] <= 31) ||
                (octets[0] === 192 && octets[1] === 168)))
                throw Error("Publication blocked: private network address");
        }
        if (rules.some(rule => text.toLowerCase().includes(rule.toLowerCase())))
            throw Error("Publication blocked: private rule");
    }
    function prepare(entries, messages, rules) {
        if (!Array.isArray(entries) || !Array.isArray(messages) || !Array.isArray(rules) ||
            rules.some(x => typeof x !== "string" || !x.trim()) ||
            !messages.length || messages.some(x => typeof x !== "string"))
            throw Error("Publication blocked: invalid preflight inputs");
        const seen = new Set();
        const checked = entries.map(entry => {
            if (!entry || Object.keys(entry).sort().join(",") !== "content,mode,path,type" ||
                entry.type !== "blob" || !["100644", "100755"].includes(entry.mode) ||
                typeof entry.path !== "string" || entry.path.includes("\\") ||
                entry.path.split("/").some(part => !part || part === "." || part === ".." || part.toLowerCase() === ".git") ||
                seen.has(entry.path.toLowerCase()))
                throw Error("Publication blocked: unsupported tree entry");
            seen.add(entry.path.toLowerCase());
            inspect(entry.path, entry.content, rules);
            return Object.freeze({...entry});
        });
        messages.forEach(message => inspect("<public message>", message, rules));
        return Object.freeze({entries: Object.freeze(checked), messages: Object.freeze([...messages])});
    }
    return Object.freeze({prepare});
})()

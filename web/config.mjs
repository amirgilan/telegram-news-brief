function match(value, pattern, label) {
  if (typeof value !== "string" || !pattern.test(value)) throw new Error(label);
  return value;
}

function sources(raw) {
  return [...new Set(raw.split(/\r?\n/).map(value => value.trim()).filter(Boolean).map(value => {
    let url;
    try { url = new URL(value); } catch { throw new Error("Each source must be a valid HTTPS URL."); }
    if (url.protocol !== "https:" || url.username || url.password || url.port)
      throw new Error("Sources must use public HTTPS without embedded credentials or custom ports.");
    url.hash = "";
    return url.href;
  }))];
}

export function buildPlan(form) {
  const name = match((form.name ?? "Telegram News Brief").trim(), /^[^\u0000-\u001f]{1,100}$/, "Enter a project name.");
  const topic = match(form.topic.trim(), /^[^\u0000-\u001f]{1,120}$/, "Enter a topic.");
  const language = match(form.language.trim(), /^[\p{L}\p{M} -]{2,48}$/u, "Enter a language name.");
  const channel = match(form.channel.trim(), /^(?:@[A-Za-z][A-Za-z0-9_]{4,31}|-100[0-9]{6,16})$/, "Enter a channel username or a -100… channel ID.");
  const owner = match(form.owner.trim(), /^[1-9][0-9]{0,15}$/, "Enter your numeric Telegram user ID.");
  const token = match(form.token.trim(), /^[0-9]{5,16}:[A-Za-z0-9_-]{20,140}$/, "Enter a Telegram bot token.");
  const gemini = match(form.gemini.trim(), /^[A-Za-z0-9_-]{20,300}$/, "Enter a Gemini API key.");
  const host = match(form.host.trim(), /^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?$/, "Enter a hostname or IPv4 address.");
  const user = match(form.sshUser.trim(), /^[a-z_][a-z0-9_-]{0,31}$/, "Enter a valid SSH username.");
  const port = Number(form.port);
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Enter an SSH port from 1 to 65535.");
  const publicKey = form.publicKey.trim();
  if (publicKey) match(publicKey, /^(?:ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(?:256|384|521)) [A-Za-z0-9+/]+={0,2}(?: [^\r\n]*)?$/, "Paste one supported SSH public key line. Private keys are rejected.");
  const feeds = sources(form.feeds);
  const pages = sources(form.pages);
  const education_feeds = sources(form.education_feeds ?? "");
  const education_pages = sources(form.education_pages ?? "");
  if (![feeds, pages, education_feeds, education_pages].some(list => list.length)) throw new Error("Add at least one feed or listing page.");
  const keywords = match(form.keywords.trim(), /^[^\u0000-\u001f]{0,500}$/, "Use one line for the keywords.");
  return {
    config: { name, topic, education_feeds, education_pages, language, keywords, channel, owner, token, gemini, feeds, pages, notebook: Boolean(form.notebook) },
    target: user + "@" + host, port, publicKey,
  };
}

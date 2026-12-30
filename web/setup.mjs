import { buildPlan } from "./config.mjs";

const byId = (id) => document.getElementById(id);
const fields = ["name", "education_feeds", "education_pages", "topic", "language", "keywords", "feeds", "pages", "token", "channel",
  "owner", "gemini", "host", "port", "sshUser", "publicKey"];
let plan;

byId("setup").addEventListener("input", () => {
  plan = undefined;
  byId("result").hidden = true;
  byId("error").textContent = "";
});
byId("setup").addEventListener("submit", (event) => {
  event.preventDefault();
  try {
    const values = Object.fromEntries(fields.map(id => [id, byId(id).value]));
    plan = buildPlan({ ...values, notebook: byId("notebook").checked });
    byId("commands").textContent = [
      `ssh -p ${plan.port} ${plan.target} 'umask 077; mkdir ~/p02-phase2-staging'`,
      `scp -P ${plan.port} -r runtime ${plan.target}:p02-phase2-staging/`,
      `chmod 600 ~/Downloads/topicbrief-private.json`,
      `scp -P ${plan.port} ~/Downloads/topicbrief-private.json ${plan.target}:p02-phase2-staging/`,
      `ssh -p ${plan.port} -t ${plan.target} 'cd ~/p02-phase2-staging && sudo bash runtime/install-profile.sh topicbrief-private.json && rm topicbrief-private.json'`
    ].join("\n");
    byId("audio").hidden = !plan.config.notebook;
    byId("audio-command").textContent = `ssh -p ${plan.port} -L 5905:127.0.0.1:5905 ${plan.target}\nsudo /opt/topicbrief/login.sh`;
    byId("key").hidden = !plan.publicKey;
    byId("key-text").textContent = plan.publicKey;
    byId("result").hidden = false;
  } catch (error) {
    plan = undefined;
    byId("result").hidden = true;
    byId("error").textContent = error.message;
  }
});
byId("download").addEventListener("click", () => {
  if (!plan) return;
  const blob = new Blob([JSON.stringify(plan.config, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = Object.assign(document.createElement("a"), { href: url, download: "topicbrief-private.json" });
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

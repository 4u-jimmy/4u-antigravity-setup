// Reusable ego-browser probe script for antigravity-setup state machine.
// Run with: ego-browser nodejs < /path/to/scripts/ego_probe.mjs
// Only checks login, Google Terms region, Google One plan, Payments profile,
// and Google Developer Program benefits status. Stops immediately on login gate.

const SPACE_NAME = "antigravity-setup-state-machine";
const existing = (await listTaskSpaces()).find((s) => s.name === SPACE_NAME);
const task = !existing
  ? await taskSpace(SPACE_NAME)
  : existing.ownership === "user"
    ? await claimTaskSpace(existing.id)
    : existing.ownership === "agentDelegatedToUser"
      ? await takeOverTaskSpace(existing.id)
      : await taskSpace(existing.id);

const page =
  (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));

// Close any extra diagnostic tabs so only p1 stays focused
for (const p of await task.pages()) {
  if (p.label !== page.label) {
    await p.close();
  }
}

// 1. Check login + Terms country first
await page.goto("https://policies.google.com/terms", {
  waitUntil: "domcontentloaded",
  timeout: 20000,
});
await page.waitForTimeout(2000);

const terms = await page.evaluate(() => {
  const text = document.body?.innerText || "";
  const countryMatch = text.match(
    /(国家\/地区版本[：:]\s*\S+|Country version[：:]\s*[^\n]+)/i
  );
  const signedOut =
    /(^|\n)(登录|Sign in)(\n|$)/.test(text) &&
    !text.includes("@gmail.com") &&
    !document.querySelector('a[aria-label*="Google 账号"], a[aria-label*="Google Account"]');
  return {
    url: location.href,
    countryLine: countryMatch ? countryMatch[0].trim() : null,
    signedIn: !signedOut,
  };
});

if (!terms.signedIn) {
  await page.goto(
    "https://accounts.google.com/ServiceLogin?continue=https://policies.google.com/terms",
    { waitUntil: "domcontentloaded", timeout: 20000 }
  );
  await task.handOff();
  console.log(
    JSON.stringify(
      {
        taskSpaceId: task.spaceId,
        state: "NEEDS_LOGIN",
        terms,
        nextAction: "User must sign in on the active login tab, then reply to resume.",
      },
      null,
      2
    )
  );
  process.exit(0);
}

// 2. Check Google One / AI plan status
await page.goto("https://one.google.com", {
  waitUntil: "domcontentloaded",
  timeout: 20000,
});
await page.waitForTimeout(2500);
const one = await page.evaluate(() => {
  const text = document.body?.innerText || "";
  const url = location.href;
  let tier = "unknown";
  if (/Google AI Ultra/i.test(text) && !url.includes("/about")) tier = "ultra";
  else if (/Google AI Pro/i.test(text) && !url.includes("/about")) tier = "pro";
  else if (/Google AI Plus/i.test(text) && !url.includes("/about")) tier = "plus";
  else if (url.includes("/about") || /Get started|升级|Upgrade|Free/i.test(text)) tier = "free_or_unsubscribed";
  return {
    url,
    tier,
    snippet: text.slice(0, 600),
  };
});

// 3. Check Payments settings country (only supported by ego-browser)
await page.goto("https://payments.google.com/gp/w/home/settings", {
  waitUntil: "domcontentloaded",
  timeout: 20000,
});
await page.waitForTimeout(2500);
const payments = await page.evaluate(() => {
  const url = location.href;
  const text = document.body?.innerText || "";
  if (url.includes("accounts.google.com")) {
    return { url, needsReauth: true, snippet: text.slice(0, 300) };
  }
  const countryMatch = text.match(
    /(国家\/地区|Country\/Region)\s*\n+\s*([^\n]+)/i
  );
  return {
    url,
    needsReauth: false,
    country: countryMatch ? countryMatch[2].trim() : null,
    snippet: text.slice(0, 600),
  };
});

// 4. If Pro/Ultra subscribed, check Google Developer Program benefits status
let devBenefits = null;
if (one.tier === "pro" || one.tier === "ultra") {
  await page.goto("https://me.developers.google.com/benefits", {
    waitUntil: "domcontentloaded",
    timeout: 20000,
  });
  await page.waitForTimeout(2500);
  devBenefits = await page.evaluate(() => ({
    url: location.href,
    title: document.title,
    snippet: (document.body?.innerText || "").slice(0, 600),
  }));
}

const unsupportedTerms =
  terms.countryLine &&
  /(中国|China|香港|Hong Kong|澳门|Macau|Russia|俄罗斯)/i.test(terms.countryLine);

let state = "READY_FOR_SUBSCRIPTION_OR_APP";
if (payments.needsReauth) {
  state = "NEEDS_PAYMENTS_REAUTH";
} else if (unsupportedTerms) {
  state = "NEEDS_REGION_CHANGE";
} else if (one.tier === "pro" || one.tier === "ultra") {
  state = "SUBSCRIBED_CHECK_CREDITS";
} else {
  state = "READY_TO_SUBSCRIBE";
}

console.log(
  JSON.stringify(
    {
      taskSpaceId: task.spaceId,
      state,
      terms,
      one,
      payments,
      devBenefits,
    },
    null,
    2
  )
);

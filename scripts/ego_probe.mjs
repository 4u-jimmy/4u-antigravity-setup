// Reusable ego-browser probe script for antigravity-setup state machine.
// Run with: ego-browser nodejs < /path/to/scripts/ego_probe.mjs
// Short-circuits immediately when already subscribed to Pro/Ultra (skips payments.google.com
// to avoid unnecessary Google sensitive-page re-authentication prompts).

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
  const hasAccountButton = !!document.querySelector(
    'a[aria-label*="Google 账号"], a[aria-label*="Google Account"], img[src*="googleusercontent.com"]'
  );
  const hasSignInLink = !!document.querySelector(
    'a[href*="accounts.google.com/ServiceLogin"]'
  );
  return {
    url: location.href,
    countryLine: countryMatch ? countryMatch[0].trim() : null,
    signedIn: hasAccountButton && !hasSignInLink,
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
  const isLanding = url.includes("/about");
  let tier = "unknown";
  if (!isLanding && /Google AI Ultra/i.test(text)) tier = "ultra";
  else if (!isLanding && /Google AI Pro/i.test(text)) tier = "pro";
  else if (!isLanding && /Google AI Plus/i.test(text)) tier = "plus";
  else if (isLanding || /Get started|升级|Upgrade|Free/i.test(text)) tier = "free_or_unsubscribed";
  return {
    url,
    tier,
    snippet: text.slice(0, 600),
  };
});

const unsupportedTerms =
  terms.countryLine &&
  /(中国|China|香港|Hong Kong|澳门|Macau|Russia|俄罗斯)/i.test(terms.countryLine);

// 3. SHORT-CIRCUIT: If already subscribed to Pro/Ultra and Terms region is valid,
// DO NOT visit payments.google.com (avoids unnecessary sensitive re-auth prompt).
// Only inspect Google Developer Program benefits and finish!
if (!unsupportedTerms && (one.tier === "pro" || one.tier === "ultra")) {
  await page.goto("https://me.developers.google.com/benefits", {
    waitUntil: "domcontentloaded",
    timeout: 20000,
  });
  await page.waitForTimeout(2500);
  const devBenefits = await page.evaluate(() => {
    const text = document.body?.innerText || "";
    const url = location.href;
    const creditsClaimed = /Applied|Claimed|Always use this billing account|已领取|已应用/i.test(text);
    const needsJoin = /Join the program|Create your developer profile|加入计划/i.test(text);
    return {
      url,
      title: document.title,
      creditsClaimed,
      needsJoin,
      snippet: text.slice(0, 600),
    };
  });

  const state = devBenefits.creditsClaimed ? "ALL_READY" : "SUBSCRIBED_CLAIM_CREDITS";
  console.log(
    JSON.stringify(
      {
        taskSpaceId: task.spaceId,
        state,
        shortCircuited: true,
        terms,
        one,
        payments: { skipped: true, reason: "already_subscribed_to_pro_or_ultra" },
        devBenefits,
      },
      null,
      2
    )
  );
  process.exit(0);
}

// 4. Only check Payments settings when the user still needs to subscribe/upgrade or fix region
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

let state = "READY_TO_SUBSCRIBE";
if (unsupportedTerms) {
  state = "NEEDS_REGION_CHANGE";
} else if (payments.needsReauth) {
  state = "NEEDS_PAYMENTS_REAUTH";
}

console.log(
  JSON.stringify(
    {
      taskSpaceId: task.spaceId,
      state,
      shortCircuited: false,
      terms,
      one,
      payments,
      devBenefits: null,
    },
    null,
    2
  )
);

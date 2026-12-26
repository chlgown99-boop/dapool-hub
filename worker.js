/**
 * MODESTY Cloudflare Worker (V88.1 — One-Touch All-Care API Edition)
 * 1) Static JS assets (/modesty-engine.js, /modesty_engine.js, /dental-engine.js, /index.html) via env.ASSETS
 * 2) Secure server-side Tilko SimpleAuth proxy (/api/tilko/*)
 * 3) Unified One-Touch All-Care API (/api/onetouch/auth, /api/onetouch/pipeline, /api/onetouch/analyze, /api/onetouch/save-drive)
 *    - Parallel NHIS (treatment + caredesc + checkup) + HIRA (drug) + GAS V44 Drive 4-folder sync
 *    - Automatic 3m/1y/2y/3y/5y disclosure classification, 30-day medication counter, optimal 3.N.5 track,
 *      unclaimed benefit radar, 3-tier design plan, and manager/client KakaoTalk handoff generation
 * 4) Unified CORS-safe GAS V44 proxy (/api/gas) & shared Dental/UI layout API (/api/dental/layout)
 */

const WORKER_VERSION = "v90.24-verified-final";
const TILKO_API_HOST = "https://api.tilko.net";
const DEFAULT_GAS_V44_URL =
  "https://script.google.com/macros/s/AKfycbzmwHgcO32bO4IXIL-aYdHNFV5lCe9t-UGhPoGM-08WufDD0pSdX55CMT9_w7FgsWwb4Q/exec";

const ALLOWED_ORIGIN_RE = /^https?:\/\/([a-z0-9-]+\.)*(ai-insurance\.co\.kr|workers\.dev|pages\.dev|imweb\.me|localhost|127\.0\.0\.1)(:\d+)?$/i;
let _CURRENT_REQ_ORIGIN = "https://ai-insurance.co.kr";
function getDynamicCorsHeaders() {
  const allowOrigin = (!_CURRENT_REQ_ORIGIN || ALLOWED_ORIGIN_RE.test(_CURRENT_REQ_ORIGIN))
    ? (_CURRENT_REQ_ORIGIN || "https://ai-insurance.co.kr")
    : "https://ai-insurance.co.kr";
  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Vary": "Origin",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Requested-With, Authorization, X-Modesty-Role, X-Modesty-Emp",
    "Access-Control-Max-Age": "86400",
  };
}
const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "https://ai-insurance.co.kr",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, X-Requested-With, Authorization, X-Modesty-Role, X-Modesty-Emp",
  "Access-Control-Max-Age": "86400",
};

function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Modesty-Version": WORKER_VERSION,
      ...getDynamicCorsHeaders(),
    },
  });
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 25000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (err && err.name === "AbortError") {
      throw new Error(`외부 서버 응답 시간 초과 (${Math.round(timeoutMs / 1000)}초)`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

function bytesToBase64(bytes) {
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

function base64ToBytes(b64) {
  const clean = String(b64 || "")
    .replace(/-----BEGIN PUBLIC KEY-----/g, "")
    .replace(/-----END PUBLIC KEY-----/g, "")
    .replace(/\s+/g, "");
  const bin = atob(clean);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function bytesToBigInt(bytes) {
  let hex = "";
  for (let i = 0; i < bytes.length; i++) {
    hex += bytes[i].toString(16).padStart(2, "0");
  }
  return BigInt("0x" + (hex || "0"));
}

function bigIntToBytes(num, length) {
  let hex = num.toString(16);
  if (hex.length % 2 !== 0) hex = "0" + hex;
  const out = new Uint8Array(length);
  const byteLen = hex.length / 2;
  const offset = length - byteLen;
  for (let i = 0; i < byteLen; i++) {
    const pos = offset + i;
    if (pos >= 0 && pos < length) {
      out[pos] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
    }
  }
  return out;
}

function modPow(base, exp, mod) {
  let result = 1n;
  let b = base % mod;
  let e = exp;
  while (e > 0n) {
    if (e & 1n) result = (result * b) % mod;
    e >>= 1n;
    b = (b * b) % mod;
  }
  return result;
}

function readDerLength(buf, offset) {
  let len = buf[offset++];
  if (len & 0x80) {
    const numBytes = len & 0x7f;
    len = 0;
    for (let i = 0; i < numBytes; i++) {
      len = (len << 8) | buf[offset++];
    }
  }
  return { len, offset };
}

function parseSpkiRsaPublicKey(spkiBytes) {
  let pos = 0;
  if (spkiBytes[pos++] !== 0x30) throw new Error("Invalid SPKI SEQUENCE");
  pos = readDerLength(spkiBytes, pos).offset;

  if (spkiBytes[pos++] !== 0x30) throw new Error("Invalid AlgorithmIdentifier");
  const algLen = readDerLength(spkiBytes, pos);
  pos = algLen.offset + algLen.len;

  if (spkiBytes[pos++] !== 0x03) throw new Error("Invalid BIT STRING");
  pos = readDerLength(spkiBytes, pos).offset;
  pos += 1;

  if (spkiBytes[pos++] !== 0x30) throw new Error("Invalid RSAPublicKey SEQUENCE");
  pos = readDerLength(spkiBytes, pos).offset;

  if (spkiBytes[pos++] !== 0x02) throw new Error("Invalid RSA modulus INTEGER");
  const nInfo = readDerLength(spkiBytes, pos);
  let nBytes = spkiBytes.slice(nInfo.offset, nInfo.offset + nInfo.len);
  pos = nInfo.offset + nInfo.len;
  while (nBytes.length > 0 && nBytes[0] === 0x00) nBytes = nBytes.slice(1);

  if (spkiBytes[pos++] !== 0x02) throw new Error("Invalid RSA exponent INTEGER");
  const eInfo = readDerLength(spkiBytes, pos);
  let eBytes = spkiBytes.slice(eInfo.offset, eInfo.offset + eInfo.len);
  while (eBytes.length > 0 && eBytes[0] === 0x00) eBytes = eBytes.slice(1);

  return {
    n: bytesToBigInt(nBytes),
    e: bytesToBigInt(eBytes),
    keyByteLen: nBytes.length,
  };
}

export function rsaPkcs1Encrypt(publicKeyBase64, plainBytes) {
  const { n, e, keyByteLen } = parseSpkiRsaPublicKey(base64ToBytes(publicKeyBase64));
  const psLen = keyByteLen - plainBytes.length - 3;
  if (psLen < 8) throw new Error("RSA key too short for PKCS#1 v1.5 payload");

  const em = new Uint8Array(keyByteLen);
  em[0] = 0x00;
  em[1] = 0x02;

  const rand = new Uint8Array(psLen * 2);
  crypto.getRandomValues(rand);
  let rIdx = 0;
  for (let i = 0; i < psLen; i++) {
    let b = 0;
    while (b === 0) {
      if (rIdx >= rand.length) {
        crypto.getRandomValues(rand);
        rIdx = 0;
      }
      b = rand[rIdx++];
    }
    em[2 + i] = b;
  }
  em[2 + psLen] = 0x00;
  em.set(plainBytes, 3 + psLen);

  const m = bytesToBigInt(em);
  const c = modPow(m, e, n);
  return bytesToBase64(bigIntToBytes(c, keyByteLen));
}

export async function aes128CbcEncrypt(aesKeyBytes, plainText) {
  const iv = new Uint8Array(16);
  const cryptoKey = await crypto.subtle.importKey(
    "raw",
    aesKeyBytes,
    { name: "AES-CBC" },
    false,
    ["encrypt"]
  );
  const data = new TextEncoder().encode(String(plainText ?? ""));
  const encrypted = await crypto.subtle.encrypt(
    { name: "AES-CBC", iv },
    cryptoKey,
    data
  );
  return bytesToBase64(new Uint8Array(encrypted));
}

let _cachedPubKey = null;
let _cachedPubKeyAt = 0;

async function getTilkoPublicKey(apiKey, forceRefresh = false) {
  const now = Date.now();
  if (!forceRefresh && _cachedPubKey && now - _cachedPubKeyAt < 10 * 60 * 1000) {
    return _cachedPubKey;
  }
  const url = `${TILKO_API_HOST}/api/Auth/GetPublicKey?APIkey=${encodeURIComponent(apiKey)}`;
  const res = await fetchWithTimeout(
    url,
    { method: "GET", headers: { "Content-Type": "application/json" } },
    15000
  );
  const text = await res.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch {
    throw new Error(`Tilko GetPublicKey 비정상 응답 (${res.status}): ${text.slice(0, 180)}`);
  }
  if (!json.PublicKey) {
    throw new Error(json.Message || `Tilko 공개키 조회 실패 (${res.status})`);
  }
  _cachedPubKey = json.PublicKey;
  _cachedPubKeyAt = now;
  return _cachedPubKey;
}

async function callTilkoApi(apiKey, apiPath, plainFields, encryptedFields, retryOnKeyError = true) {
  const rsaPubKey = await getTilkoPublicKey(apiKey, !retryOnKeyError);
  const aesKey = new Uint8Array(16);
  crypto.getRandomValues(aesKey);
  const encKeyHeader = rsaPkcs1Encrypt(rsaPubKey, aesKey);

  const bodyObj = { ...(plainFields || {}) };
  for (const [k, v] of Object.entries(encryptedFields || {})) {
    bodyObj[k] = await aes128CbcEncrypt(aesKey, v);
  }

  const res = await fetchWithTimeout(
    `${TILKO_API_HOST}${apiPath}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "API-KEY": apiKey,
        "ENC-KEY": encKeyHeader,
      },
      body: JSON.stringify(bodyObj),
    },
    25000
  );

  const text = await res.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch {
    return {
      Status: "ERROR",
      HttpStatus: res.status,
      Message: `Tilko 비정상 응답 (${res.status})`,
      RawSnippet: text.slice(0, 300),
    };
  }

  if (
    retryOnKeyError &&
    json &&
    json.Status !== "OK" &&
    /ENC-KEY|PublicKey|복호화|암호화/i.test(String(json.Message || ""))
  ) {
    _cachedPubKey = null;
    _cachedPubKeyAt = 0;
    return callTilkoApi(apiKey, apiPath, plainFields, encryptedFields, false);
  }

  return json;
}

export function normalizeBirth(v) {
  const d = String(v || "").replace(/\D/g, "");
  if (d.length === 8) return d;
  if (d.length === 6) {
    const yy = parseInt(d.slice(0, 2), 10);
    return (yy <= 29 ? "20" : "19") + d;
  }
  return d;
}

export function normalizePhone(v) {
  let d = String(v || "").replace(/\D/g, "");
  if (d.startsWith("8210") && d.length >= 11) d = "0" + d.slice(2);
  else if (d.startsWith("82") && d.length >= 11) d = "0" + d.slice(2);
  return d;
}

export function calcInsuranceAge(birth8Raw, refDateObj) {
  const b8 = normalizeBirth(birth8Raw);
  if (b8.length !== 8) return null;
  const by = parseInt(b8.slice(0, 4), 10);
  const bm = parseInt(b8.slice(4, 6), 10);
  const bd = parseInt(b8.slice(6, 8), 10);
  if (!by || bm < 1 || bm > 12 || bd < 1 || bd > 31) return null;

  const now = refDateObj instanceof Date ? refDateObj : new Date();
  const ny = now.getFullYear();
  const nm = now.getMonth() + 1;
  const nd = now.getDate();

  let manAge = ny - by;
  if (nm < bm || (nm === bm && nd < bd)) manAge -= 1;

  const lastBdayYear = nm < bm || (nm === bm && nd < bd) ? ny - 1 : ny;
  let sangM = bm + 6;
  let sangYOffset = 0;
  if (sangM > 12) {
    sangM -= 12;
    sangYOffset = 1;
  }
  const sangMaxDay = new Date(lastBdayYear + sangYOffset, sangM, 0).getDate();
  const sangD = Math.min(bd, sangMaxDay);
  const sangThisCycle = new Date(lastBdayYear + sangYOffset, sangM - 1, sangD);
  const todayMid = new Date(ny, nm - 1, nd);
  const insAge = todayMid >= sangThisCycle ? manAge + 1 : manAge;

  let nextSang = sangThisCycle;
  if (todayMid >= sangThisCycle) {
    const ny2 = lastBdayYear + 1 + sangYOffset;
    const maxD2 = new Date(ny2, sangM, 0).getDate();
    nextSang = new Date(ny2, sangM - 1, Math.min(bd, maxD2));
  }
  const dDay = Math.max(0, Math.round((nextSang.getTime() - todayMid.getTime()) / 86400000));
  const sangLabel = `${String(sangM).padStart(2, "0")}.${String(sangD).padStart(2, "0")}`;

  return {
    birth8: b8,
    birth6: b8.slice(2, 8),
    manAge,
    insAge,
    sangMonth: sangM,
    sangDay: sangD,
    sangLabel,
    sangDday: dDay,
    sangUrgent: dDay <= 45,
  };
}

function summarizeTilkoResults(results) {
  let totalRecords = 0;
  const counts = {};
  for (const [k, r] of Object.entries(results || {})) {
    let n = 0;
    if (r && Array.isArray(r.ResultList)) n = r.ResultList.length;
    else if (r && Array.isArray(r.ResultData)) n = r.ResultData.length;
    else if (r && r.ResultData && Array.isArray(r.ResultData.ResultList)) n = r.ResultData.ResultList.length;
    counts[k] = n;
    totalRecords += n;
  }
  return { totalRecords, counts, fetchedAt: new Date().toISOString() };
}

function extractTilkoArray(r) {
  if (!r) return [];
  if (Array.isArray(r.ResultList)) return r.ResultList;
  if (Array.isArray(r.ResultData)) return r.ResultData;
  if (r.ResultData && Array.isArray(r.ResultData.ResultList)) return r.ResultData.ResultList;
  return [];
}

function parseFlexDate(raw) {
  const s = String(raw || "").trim();
  const m = s.match(/(20\d{2}|19\d{2})[-./년\s]*(\d{1,2})[-./월\s]*(\d{1,2})/);
  if (!m) return null;
  const y = parseInt(m[1], 10);
  const mo = parseInt(m[2], 10);
  const da = parseInt(m[3], 10);
  if (mo < 1 || mo > 12 || da < 1 || da > 31) return null;
  return `${y}-${String(mo).padStart(2, "0")}-${String(da).padStart(2, "0")}`;
}

/**
 * Core Server-Side One-Touch All-Care Clinical & Design Synthesizer
 * Normalizes Tilko NHIS/HIRA records + free-text medical notes + checkup metrics + existing contracts
 * into a complete 1-Touch Field Decision Package.
 */
export function buildOneTouchAllCarePlan(input = {}, nowRef = new Date()) {
  const customerName = String(input.userName || input.customerName || "상담고객").trim() || "상담고객";
  const birth8 = normalizeBirth(input.birthDate || input.birth8 || "");
  const ageMeta = calcInsuranceAge(birth8, nowRef);
  const plannerName = String(input.plannerName || "담당 설계사").trim();
  const jobClass = String(input.jobClass || "사무직(1급)").trim();
  const isSelfContract = Boolean(input.isSelfContract);
  const wantedFocus = String(input.wantedFocus || "암·뇌·심 주요치료비 + 수술/입원 밸런스").trim();
  const payTerms = Array.isArray(input.payTerms) && input.payTerms.length ? input.payTerms : ["20년납 90세/100세만기"];

  const events = [];
  const tilkoResults = input.tilkoResults || {};

  // 1) Normalize Tilko NHIS treatment / caredesc / HIRA drug
  for (const [srcKey, rawBlock] of Object.entries(tilkoResults)) {
    const arr = extractTilkoArray(rawBlock);
    for (const row of arr) {
      if (!row || typeof row !== "object") continue;
      const dateIso =
        parseFlexDate(
          row.JinRyoGaesiIl ||
            row.JinRyoIl ||
            row.JoJeIl ||
            row.StartDate ||
            row.TreatDate ||
            row.CheckUpDate ||
            row.GunJinIl ||
            row.ByungUiWonBangMunIl ||
            ""
        ) || "";
      const orgName = String(
        row.ByungUiWonYakGukMyung ||
          row.YakGukMyung ||
          row.HospitalName ||
          row.OrgName ||
          row.GumJinGiGwanMyung ||
          ""
      ).trim();
      const diag = String(
        row.SangByungMyung ||
          row.JinRyoHyungTae ||
          row.DiseaseName ||
          row.DrugName ||
          row.YakPumMyung ||
          row.SungBunMyung ||
          ""
      ).trim();
      const daysNum =
        parseInt(
          String(
            row.TuYakYoYangIlSu ||
              row.ChongTuYakIlSu ||
              row.BangMunIpWonIlSu ||
              row.DrugDays ||
              row.VisitDays ||
              "0"
          ).replace(/\D/g, ""),
          10
        ) || 0;
      const kind = String(row.JinRyoHyungTae || row.TreatType || srcKey || "").trim();
      if (dateIso || orgName || diag) {
        events.push({
          date: dateIso,
          org: orgName || (srcKey === "drug" ? "조제약국" : "병의원"),
          detail: [kind, diag].filter(Boolean).join(" · ") || "진료/조제 내역",
          medDays: /약|조제|처방|투약|drug/i.test(srcKey + " " + kind + " " + orgName) ? daysNum : 0,
          visitDays: daysNum || 1,
          isHospitalized: /입원/.test(kind + " " + diag),
          isSurgery: /수술|절제|시술|봉합|제왕절개|백내장|용종/.test(kind + " " + diag),
          source: srcKey,
        });
      }
    }
  }

  // 2) Parse free-form pasted HIRA / MOHOM medical text lines
  const rawText = String(input.rawMedicalText || "").trim();
  if (rawText) {
    const lines = rawText.split(/\r?\n/);
    for (const ln of lines) {
      const clean = ln.trim();
      if (clean.length < 4) continue;
      const d = parseFlexDate(clean);
      const dayMatch = clean.match(/(\d{1,3})\s*일(?:분|투약|처방|입원)?/);
      const daysVal = dayMatch ? parseInt(dayMatch[1], 10) : 0;
      const isPharm = /약국|조제|처방|투약|정\b|캡슐|밀리그램|mg/i.test(clean);
      const isHosp = /입원/.test(clean);
      const isSurg = /수술|절제|용종|백내장|시술|봉합|제왕절개|골절/.test(clean);
      if (d || isPharm || isHosp || isSurg || /[가-힣]{2,}(?:의원|병원|내과|외과|정형|치과|안과|피부|산부인과)/.test(clean)) {
        events.push({
          date: d || "",
          org: "텍스트판독",
          detail: clean.slice(0, 140),
          medDays: isPharm ? daysVal : 0,
          visitDays: daysVal || 1,
          isHospitalized: isHosp,
          isSurgery: isSurg,
          source: "manual_text",
        });
      }
    }
  }

  // Sort newest first
  events.sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));

  // 3) 5-Window Disclosure Classification (3m / 1y / 2y / 3y / 5y) & Medication Day Counter
  const todayMs = new Date(nowRef.getFullYear(), nowRef.getMonth(), nowRef.getDate()).getTime();
  const within3m = [];
  const within1y = [];
  const within2yMajor = [];
  const within3yMajor = [];
  const within5yMajor = [];
  const unclaimedCandidates = [];
  let totalMedDays5y = 0;
  const chronicBuckets = {};

  const CHRONIC_MAP = [
    { key: "고혈압·순환계", re: /고혈압|혈압|암로디핀|텔미사르탄|발사르탄|로사르탄|I10|I11/i },
    { key: "당뇨·혈당", re: /당뇨|메트포르민|글리메피리드|자누비아|혈당|E11|E10|E14/i },
    { key: "고지혈증·콜레스테롤", re: /고지혈|콜레스테롤|스타틴|아토르바|로수바|E78/i },
    { key: "갑상선·내분비", re: /갑상선|씬지로이드|레보티록신|E03|E05/i },
    { key: "위장·역류성식도염", re: /위염|식도염|역류성|궤양|라베프라졸|에소메프라졸|K21|K29/i },
  ];

  const CLAIM_RADAR_RULES = [
    { tag: "수술·시술비 확인", re: /용종|폴립|백내장|치핵|제왕절개|봉합|절제|수술|시술|체외충격파|도수/i },
    { tag: "입원일당·실손 확인", re: /입원|응급|골절|화상|깁스|MRI|CT|내시경/i },
    { tag: "치과 청구 확인", re: /치주|잇몸|발치|임플란트|크라운|보철|신경치료/i },
  ];

  for (const ev of events) {
    let diffDays = 180; // undated lines default inside 1y check
    if (ev.date) {
      const [yy, mm, dd] = ev.date.split("-").map((n) => parseInt(n, 10));
      const evMs = new Date(yy, mm - 1, dd).getTime();
      diffDays = Math.max(0, Math.round((todayMs - evMs) / 86400000));
    }
    if (diffDays > 1826) continue; // older than 5 years

    const summaryLine = `${ev.date || "일자미상"} | ${ev.org} | ${ev.detail}${ev.medDays ? ` (${ev.medDays}일분)` : ""}`;
    totalMedDays5y += ev.medDays || 0;

    for (const cm of CHRONIC_MAP) {
      if (cm.re.test(ev.detail)) {
        chronicBuckets[cm.key] = (chronicBuckets[cm.key] || 0) + Math.max(ev.medDays || 0, 1);
      }
    }

    if (diffDays <= 90) within3m.push({ ...ev, diffDays, summaryLine });
    if (diffDays <= 365 && /검사|재검|초음파|내시경|CT|MRI|조직|혈액/i.test(ev.detail)) {
      within1y.push({ ...ev, diffDays, summaryLine });
    }

    const isMajor5y =
      ev.isHospitalized ||
      ev.isSurgery ||
      (ev.visitDays >= 7 && !ev.medDays) ||
      ev.medDays >= 30 ||
      /암|악성신생물|뇌졸중|뇌출혈|뇌경색|심근경색|협심증|간경화|투석/i.test(ev.detail);

    if (isMajor5y) {
      within5yMajor.push({ ...ev, diffDays, summaryLine });
      if (diffDays <= 1095) within3yMajor.push({ ...ev, diffDays, summaryLine });
      if (diffDays <= 730) within2yMajor.push({ ...ev, diffDays, summaryLine });
    }

    for (const rule of CLAIM_RADAR_RULES) {
      if (rule.re.test(ev.detail) && unclaimedCandidates.length < 8) {
        unclaimedCandidates.push({
          tag: rule.tag,
          date: ev.date || "최근 5년 내",
          summary: `${ev.org} · ${ev.detail}`,
        });
        break;
      }
    }
  }

  for (const [cKey, cDays] of Object.entries(chronicBuckets)) {
    if (cDays >= 30 && !within5yMajor.some((x) => x.detail.includes(cKey))) {
      within5yMajor.push({
        date: "5년 누적합산",
        org: "처방일수 합산",
        detail: `${cKey} 누적 투약 ${cDays}일 (30일 초과 고지 대상)`,
        medDays: cDays,
        diffDays: 365,
        summaryLine: `[30일초과 경고] ${cKey} 누적 투약 ${cDays}일`,
      });
    }
  }

  // 4) Checkup anomaly flags (optional input.checkup: { bp, glucose, chol, liver })
  const chk = input.checkup || {};
  const checkupAlerts = [];
  if (chk.bp && /1[4-9]\d|[2]\d\d/.test(String(chk.bp))) checkupAlerts.push(`혈압 주의 (${chk.bp})`);
  if (chk.glucose && (parseFloat(chk.glucose) >= 126 || parseFloat(chk.glucose) >= 6.5)) {
    checkupAlerts.push(`혈당/당화혈색소 주의 (${chk.glucose})`);
  }
  if (chk.liver && parseFloat(chk.liver) >= 60) checkupAlerts.push(`간수치 주의 (${chk.liver})`);
  if (chk.chol && parseFloat(chk.chol) >= 240) checkupAlerts.push(`콜레스테롤 주의 (${chk.chol})`);

  // 5) Automatic Optimal Underwriting Track Recommendation
  const maxChronicDays = Object.values(chronicBuckets).reduce((m, v) => Math.max(m, v), 0);
  let recommendedTrack = {
    code: "STANDARD",
    badge: "일반표준체 · 건강체(우량체) 검토",
    reason: "최근 3개월 진찰·투약 및 5년 내 입원·수술·30일 이상 투약 이력이 확인되지 않아 보험료가 가장 저렴한 표준체/건강체 우선 심사가 유리합니다.",
    waitUntilDate: null,
  };

  if (within2yMajor.length > 0) {
    recommendedTrack = {
      code: "3.1.5_OR_3.0.5",
      badge: "3.1.5 / 3.0.5 초간편 유병자 트랙",
      reason: `최근 2년 이내 입원·수술 또는 중대 치료 이력(${within2yMajor.length}건)이 확인되어 1년/무입원수술 고지형 초간편 트랙 비교가 적합합니다.`,
      waitUntilDate: null,
    };
  } else if (within3yMajor.length > 0) {
    recommendedTrack = {
      code: "3.2.5",
      badge: "3.2.5 간편심사 트랙",
      reason: `최근 2년 내 입원·수술은 없으나 3년 내 이력(${within3yMajor.length}건)이 있어 3.2.5 간편 플랜이 유리합니다.`,
      waitUntilDate: null,
    };
  } else if (within5yMajor.length > 0 || maxChronicDays >= 30) {
    recommendedTrack = {
      code: "3.3.5_OR_3.5.5_EX",
      badge: "3.3.5 간편 (또는 만성질환 예외형 3.5.5)",
      reason: `3년 내 입원·수술은 없으나 5년 내 수술/입원 또는 30일 이상 투약 이력이 있어 3.3.5 간편 및 고혈압·고지혈 경증예외 플랜 동시 비교를 권장합니다.`,
      waitUntilDate: null,
    };
  } else if (events.length > 0 && within3m.length === 0) {
    recommendedTrack = {
      code: "STANDARD_OR_3.10.5",
      badge: "일반표준체 + 3.10.5 초경증 동시비교",
      reason: "입원·수술·30일 초과 투약이 없어 일반표준체(부담보 없는 인수 우선)와 3.10.5 초경증 간편 보험료를 1:1 비교하는 것이 가장 유리합니다.",
      waitUntilDate: null,
    };
  }

  let threeMonthClearDate = null;
  if (within3m.length > 0 && within3m[0].date) {
    const [y, m, d] = within3m[0].date.split("-").map((n) => parseInt(n, 10));
    const clr = new Date(y, m - 1, d + 91);
    threeMonthClearDate = `${clr.getFullYear()}-${String(clr.getMonth() + 1).padStart(2, "0")}-${String(clr.getDate()).padStart(2, "0")}`;
  }

  // 6) Existing Contract Keep / Adjust Summary + 3-Tier Design Plans
  const existingContracts = Array.isArray(input.existingContracts) ? input.existingContracts : [];
  let totalExistingPrem = 0;
  const keepList = [];
  const reviewList = [];

  for (const c of existingContracts) {
    const prem = Number(c.monthlyPrem || c.premium || 0) || 0;
    totalExistingPrem += prem;
    const nm = `${c.insurer || "보험사"} ${c.productName || c.name || "보유계약"}`.trim();
    if (/실손|실비|배상|비갱신|납입완료/i.test(nm + " " + (c.note || ""))) {
      keepList.push(`${nm}${prem ? ` (${prem.toLocaleString()}원)` : ""} → 핵심유지 권고`);
    } else {
      reviewList.push(`${nm}${prem ? ` (${prem.toLocaleString()}원)` : ""} → 중복·갱신 효율 점검`);
    }
  }

  const baseTrackName = recommendedTrack.badge.split(" ")[0];
  const plans = [
    {
      tier: "1안 · 필수실속형",
      target: "핵심 3대 중대질환 치료비 공백만 최소 비용으로 보강",
      track: baseTrackName,
      items: ["암주요치료비(표적·면역항암 포함) 핵심구간", "뇌혈관·허혈성심장 진단 및 순환계 주요치료", "배상책임·기본 질병/상해 수술비"],
    },
    {
      tier: "2안 · 밸런스표준형 (추천)",
      target: `${wantedFocus} 중심 비갱신 주력 설계`,
      track: recommendedTrack.badge,
      items: ["3대 진단비 + 암·순환계 주요치료비 표준한도", "1~5종 수술비 + N대 질병수술비 빈틈 보완", "상급병실/간병인 사용일당 실전 조합"],
    },
    {
      tier: "3안 · 올케어완성형",
      target: "장기 투병·간병·수술·후유장해까지 한 번에 종결",
      track: recommendedTrack.badge,
      items: ["통합암/전이암 및 상급종합병원 주요치료비 강화", "뇌·심장 산정특례 + 혈전용해/스텐트 치료 보강", "간병인 사용일당(체증형) + 가족일상배상 풀세팅"],
    },
  ];

  const executionOrder = [
    `1단계 [고지·상령 체크]: ${ageMeta ? `보험나이 ${ageMeta.insAge}세 (상령일 ${ageMeta.sangLabel} · D-${ageMeta.sangDday})` : "생년월일 기준 상령일 확인"}${threeMonthClearDate ? ` / 3개월 최근진료 경과일(${threeMonthClearDate}) 체크` : ""}`,
    `2단계 [복수 원수사 선심사]: [${recommendedTrack.badge}] 기준으로 손보 주력 2~3개사 사전심사 동시 진행`,
    "3단계 [최종 승낙 후 정리]: 신계약 정상 승낙 및 청약 완료 확인 후에만 기존 중복·비효율 특약 감액/조정 진행 (선해지 절대 금지)",
  ];

  // 7) Build Manager Handoff KakaoTalk (설매 심사의뢰톡) & Client Briefing KakaoTalk
  const ageStr = ageMeta
    ? `${ageMeta.birth6}-******* (만 ${ageMeta.manAge}세 / 보험나이 ${ageMeta.insAge}세 · 상령일 ${ageMeta.sangLabel}${ageMeta.sangUrgent ? ` [D-${ageMeta.sangDday} 임박]` : ""})`
    : birth8 || "생년월일 확인필요";

  const disclosureLines = [];
  if (within3m.length) disclosureLines.push(`• [3개월 이내] ${within3m.slice(0, 3).map((x) => x.summaryLine).join(" / ")}`);
  if (within1y.length) disclosureLines.push(`• [1년 내 검사] ${within1y.slice(0, 2).map((x) => x.summaryLine).join(" / ")}`);
  if (within5yMajor.length) disclosureLines.push(`• [5년 주요이력] ${within5yMajor.slice(0, 4).map((x) => x.summaryLine).join(" / ")}`);
  if (checkupAlerts.length) disclosureLines.push(`• [검진 참고] ${checkupAlerts.join(", ")}`);
  for (const [ck, cd] of Object.entries(chronicBuckets)) {
    disclosureLines.push(`• [투약합산] ${ck}: 누적 ${cd}일${cd >= 30 ? " (30일 초과 고지)" : cd >= 25 ? " (25일 주의)" : ""}`);
  }
  if (!disclosureLines.length) {
    disclosureLines.push("• 확인된 3개월/1년/5년 특이 고지이력 없음 (표준체·건강체 우선 검토)");
  }

  const managerKakaoText = [
    `📋 [원터치 심사·설계 요청드립니다${isSelfContract ? " · ★본인계약" : ""}]`,
    `• 피보험자: ${customerName} (${ageStr})`,
    `• 직업/급수: ${jobClass}`,
    `• 추천트랙: ${recommendedTrack.badge}`,
    `• 희망방향: ${wantedFocus}`,
    `• 요청납기: ${payTerms.join(" / ")}${payTerms.length >= 2 ? " (납기별 비교 부탁드립니다)" : ""}`,
    "",
    "■ 3·1·5년 병력 및 투약 자동판독 요약",
    ...disclosureLines,
    "",
    `감사합니다! (${plannerName})`,
  ].join("\n");

  const clientKakaoText = [
    `[${customerName} 고객님 AI 기반 보험 올케어 기초점검 요약]`,
    ageMeta ? `• 기준연령: 보험나이 ${ageMeta.insAge}세 (상령일 ${ageMeta.sangLabel})` : "",
    existingContracts.length
      ? `• 보유계약 기초확인: 총 ${existingContracts.length}건${totalExistingPrem ? ` (월 약 ${totalExistingPrem.toLocaleString()}원)` : ""}`
      : "• 보유증권 및 진료·투약 기초자료 정리가 완료되었습니다.",
    unclaimedCandidates.length
      ? `• 놓치신 보험금 청구 확인 권장: ${unclaimedCandidates.map((u) => u.tag).slice(0, 3).join(", ")} (${unclaimedCandidates.length}건)`
      : "• 기존 유지할 핵심 담보와 보강이 필요한 치료비 항목을 1~3안으로 정리해 두었습니다.",
    "",
    "※ 기존 계약을 해지하고 신계약을 체결할 경우 질병·연령 증가로 가입 거절·보험료 인상 및 면책기간 재적용 등 불이익이 발생할 수 있으므로, 반드시 새 계약 심사 승낙 확인 후 약관 기준으로 상세히 안내드리겠습니다.",
    `- (주)더금융서비스 MODESTY ${plannerName} 드림`,
  ]
    .filter(Boolean)
    .join("\n");

  const mohomText = events
    .slice(0, 60)
    .map((e) => `${e.date || "일자미상"} | ${e.org} | ${e.detail}${e.medDays ? ` | 투약 ${e.medDays}일` : ""}`)
    .join("\n");

  return {
    ok: true,
    version: WORKER_VERSION,
    customerName,
    ageMeta,
    counts: {
      totalEvents: events.length,
      within3m: within3m.length,
      within1y: within1y.length,
      within2yMajor: within2yMajor.length,
      within3yMajor: within3yMajor.length,
      within5yMajor: within5yMajor.length,
      totalMedDays5y,
      unclaimedCount: unclaimedCandidates.length,
    },
    chronicBuckets,
    checkupAlerts,
    threeMonthClearDate,
    recommendedTrack,
    within3m: within3m.slice(0, 12),
    within1y: within1y.slice(0, 10),
    within5yMajor: within5yMajor.slice(0, 15),
    unclaimedCandidates,
    existingSummary: {
      count: existingContracts.length,
      totalMonthlyPrem: totalExistingPrem,
      keepList,
      reviewList,
    },
    plans,
    executionOrder,
    managerKakaoText,
    clientKakaoText,
    mohomText,
  };
}

async function handleTilkoRoute(request, env, pathname) {
  if (pathname === "/api/tilko/health") {
    return jsonResponse({
      ok: true,
      version: WORKER_VERSION,
      configured: Boolean(env && env.TILKO_API_KEY && String(env.TILKO_API_KEY).trim().length >= 8),
      host: TILKO_API_HOST,
    });
  }

  const apiKey = env && env.TILKO_API_KEY ? String(env.TILKO_API_KEY).trim() : "";
  if (!apiKey) {
    return jsonResponse(
      {
        ok: false,
        error: "CLOUDFLARE_SECRET_MISSING",
        message: "Cloudflare Workers 설정(Variables and Secrets)에 TILKO_API_KEY 시크릿을 먼저 등록해 주세요.",
      },
      503
    );
  }

  if (request.method !== "POST") {
    return jsonResponse({ ok: false, message: "POST 요청만 지원합니다." }, 405);
  }

  let payload;
  try {
    payload = await request.json();
  } catch {
    return jsonResponse({ ok: false, message: "잘못된 JSON 요청입니다." }, 400);
  }


  if (pathname === "/api/tilko/credit4u/contracts") {
    const userId = String(payload.userId || "").trim();
    const userPassword = String(payload.userPassword || "").trim();
    const contractStatus = String(payload.contractStatus || "");
    if (!userId || !userPassword) {
      return jsonResponse({ ok: false, message: "내보험다보여(Credit4u) 아이디와 비밀번호를 입력해 주세요." }, 400);
    }
    try {
      const [hyRes, pmntRes] = await Promise.all([
        callTilkoApi(
          apiKey,
          "/api/v1.0/Credit4u/ContractHyData",
          { ContractStatus: contractStatus },
          { UserID: userId, UserPassword: userPassword }
        ),
        payload.includePayouts
          ? callTilkoApi(
              apiKey,
              "/api/v1.0/Credit4u/ContractPmntData",
              {},
              { UserID: userId, UserPassword: userPassword }
            )
          : Promise.resolve(null),
      ]);

      const contracts = extractTilkoArray(hyRes);
      const payouts = pmntRes ? extractTilkoArray(pmntRes) : [];
      const ok = hyRes && (hyRes.Status === "OK" || Number(hyRes.ErrorCode) === 0 || contracts.length > 0);
      return jsonResponse({
        ok,
        contracts,
        payouts,
        pointBalance: (pmntRes && pmntRes.PointBalance) || (hyRes && hyRes.PointBalance) || null,
        errorCode: hyRes && hyRes.ErrorCode,
        targetCode: hyRes && hyRes.TargetCode,
        message: (hyRes && (hyRes.TargetMessage || hyRes.Message)) || (ok ? "내보험다보여 계약조회 완료" : "Credit4u 조회 실패"),
      });
    } catch (err) {
      return jsonResponse({ ok: false, message: `내보험다보여(Credit4u) 통신 오류: ${err.message}` }, 502);
    }
  }

  if (pathname === "/api/tilko/credit4u/payouts") {
    const userId = String(payload.userId || "").trim();
    const userPassword = String(payload.userPassword || "").trim();
    if (!userId || !userPassword) {
      return jsonResponse({ ok: false, message: "내보험다보여(Credit4u) 아이디와 비밀번호를 입력해 주세요." }, 400);
    }
    try {
      const pmntRes = await callTilkoApi(
        apiKey,
        "/api/v1.0/Credit4u/ContractPmntData",
        {},
        { UserID: userId, UserPassword: userPassword }
      );
      const payouts = extractTilkoArray(pmntRes);
      const ok = pmntRes && (pmntRes.Status === "OK" || Number(pmntRes.ErrorCode) === 0 || payouts.length > 0);
      return jsonResponse({
        ok,
        payouts,
        pointBalance: pmntRes && pmntRes.PointBalance,
        errorCode: pmntRes && pmntRes.ErrorCode,
        message: (pmntRes && (pmntRes.TargetMessage || pmntRes.Message)) || "실손 지급내역 조회 완료",
      });
    } catch (err) {
      return jsonResponse({ ok: false, message: `실손 지급내역 조회 오류: ${err.message}` }, 502);
    }
  }

  if (pathname === "/api/tilko/credit4u/sms-verify") {
    const userId = String(payload.userId || "").trim();
    const userPassword = String(payload.userPassword || "").trim();
    const identityNumber = String(payload.identityNumber || "").replace(/\D/g, "");
    const authSmsCode = String(payload.authSmsCode || "").trim();
    if (!userId || !userPassword || identityNumber.length < 13 || !authSmsCode) {
      return jsonResponse({ ok: false, message: "ID, 비밀번호, 주민등록번호 13자리, SMS 인증번호를 모두 입력해 주세요." }, 400);
    }
    try {
      const res = await callTilkoApi(
        apiKey,
        "/api/v1.0/Credit4u/CheckedSelfAuthMobile",
        { AuthSmsCode: authSmsCode },
        { UserID: userId, UserPassword: userPassword, IdentityNumber: identityNumber }
      );
      const ok = res && (res.Status === "OK" || Number(res.ErrorCode) === 0);
      return jsonResponse({
        ok,
        pointBalance: res && res.PointBalance,
        message: (res && (res.TargetMessage || res.Message)) || (ok ? "SMS 본인인증 완료" : "SMS 본인인증 실패"),
      });
    } catch (err) {
      return jsonResponse({ ok: false, message: `SMS 본인인증 오류: ${err.message}` }, 502);
    }
  }

  if (pathname === "/api/tilko/auth") {
    const service = payload.service === "hira" ? "hira" : "nhis";
    const privateAuthType = String(payload.privateAuthType ?? "0");
    const userName = String(payload.userName || "").trim();
    const birthDate = normalizeBirth(payload.birthDate);
    const phone = normalizePhone(payload.phone);

    if (!userName || birthDate.length !== 8 || phone.length < 10) {
      return jsonResponse(
        { ok: false, message: "이름, 생년월일(6자리 또는 8자리), 휴대폰번호를 정확히 입력해 주세요." },
        400
      );
    }

    const endpoint =
      service === "hira"
        ? "/api/v1.0/hirasimpleauth/simpleauthrequest"
        : "/api/v1.0/nhissimpleauth/simpleauthrequest";

    try {
      const res = await callTilkoApi(
        apiKey,
        endpoint,
        { PrivateAuthType: privateAuthType },
        {
          UserName: userName,
          BirthDate: birthDate,
          UserCellphoneNumber: phone,
        }
      );

      const rd = res.ResultData || {};
      const ok = res.Status === "OK" || Boolean(rd.CxId || rd.Token || rd.TxId);
      return jsonResponse({
        ok,
        service,
        authSession: {
          CxId: rd.CxId || "",
          PrivateAuthType: rd.PrivateAuthType || privateAuthType,
          ReqTxId: rd.ReqTxId || "",
          Token: rd.Token || "",
          TxId: rd.TxId || "",
        },
        pointBalance: res.PointBalance ?? null,
        message: res.Message || (ok ? "고객 휴대폰으로 간편인증 요청을 발송했습니다." : "간편인증 요청 실패"),
        errorCode: res.ErrorCode ?? null,
        targetMessage: res.TargetMessage || "",
      });
    } catch (err) {
      return jsonResponse({ ok: false, message: `틸코 인증 요청 오류: ${err.message}` }, 502);
    }
  }

  if (pathname === "/api/tilko/query") {
    const service = payload.service === "hira" ? "hira" : "nhis";
    const sess = payload.authSession || {};
    const userName = String(payload.userName || "").trim();
    const birthDate = normalizeBirth(payload.birthDate);
    const phone = normalizePhone(payload.phone);
    const targets =
      Array.isArray(payload.targets) && payload.targets.length
        ? payload.targets
        : service === "hira"
          ? ["drug"]
          : ["treatment", "caredesc"];

    if (!sess.CxId && !sess.Token && !sess.TxId) {
      return jsonResponse({ ok: false, message: "먼저 1단계 간편인증 요청을 발송해 주세요." }, 400);
    }

    const plainAuth = {
      CxId: sess.CxId || "",
      PrivateAuthType: String(sess.PrivateAuthType ?? "0"),
      ReqTxId: sess.ReqTxId || "",
      Token: sess.Token || "",
      TxId: sess.TxId || "",
    };
    const encUser = {
      UserName: userName,
      BirthDate: birthDate,
      UserCellphoneNumber: phone,
    };

    const ENDPOINT_MAP = {
      logincheck: "/api/v1.0/nhissimpleauth/logincheck",
      treatment: "/api/v1.0/nhissimpleauth/retrievetreatmentinjectioninformationperson",
      caredesc: "/api/v1.0/nhissimpleauth/retrievecaredesclist",
      checkup: "/api/v1.0/nhissimpleauth/ggpab003m0105",
      drug: "/api/v1.0/hirasimpleauth/hiraa050300000100",
    };

    const results = {};
    let latestBalance = null;
    let anyOk = false;
    const errors = [];

    await Promise.all(
      targets.map(async (t) => {
        const ep = ENDPOINT_MAP[t];
        if (!ep) return;
        try {
          const extraPlain = t === "checkup" && payload.year ? { Year: String(payload.year) } : {};
          const r = await callTilkoApi(apiKey, ep, { ...plainAuth, ...extraPlain }, encUser);
          results[t] = r;
          if (r && r.PointBalance != null) latestBalance = r.PointBalance;
          if (r && (r.Status === "OK" || Array.isArray(r.ResultList) || r.ResultData)) {
            anyOk = true;
          } else {
            errors.push(`${t}: ${(r && (r.TargetMessage || r.Message)) || "조회 실패"}`);
          }
        } catch (err) {
          results[t] = { Status: "ERROR", Message: err.message };
          errors.push(`${t}: ${err.message}`);
        }
      })
    );

    return jsonResponse({
      ok: anyOk,
      service,
      pointBalance: latestBalance,
      summary: summarizeTilkoResults(results),
      results,
      errors,
      message: anyOk
        ? "조회가 완료되었습니다."
        : errors[0] || "고객이 휴대폰 간편인증을 완료했는지 확인 후 다시 눌러주세요.",
    });
  }

  return jsonResponse({ ok: false, message: "지원하지 않는 Tilko 엔드포인트입니다." }, 404);
}

async function handleOneTouchRoute(request, env, pathname) {
  if (request.method !== "POST") {
    return jsonResponse({ ok: false, message: "POST 요청만 지원합니다." }, 405);
  }
  let payload;
  try {
    payload = await request.json();
  } catch {
    return jsonResponse({ ok: false, message: "잘못된 JSON 요청입니다." }, 400);
  }

  // 1) Zero-point instant server analysis (works with pasted text, MOHOM PDF contracts, checkup metrics)
  if (pathname === "/api/onetouch/analyze") {
    const plan = buildOneTouchAllCarePlan(payload);
    return jsonResponse(plan, 200);
  }

  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;

  // 2) One-Touch Google Drive customer folder archiving
  if (pathname === "/api/onetouch/save-drive") {
    try {
      const customerName = String(payload.customerName || "상담고객").trim();
      const plannerName = String(payload.plannerName || "").trim();
      const plannerCode = String(payload.plannerCode || "").trim();
      const reportHtml = String(payload.reportHtml || "").trim();
      const fileName =
        String(payload.fileName || "").trim() ||
        `${customerName}_원터치올케어설계_${new Date().toISOString().slice(0, 10)}.html`;
      const b64 = bytesToBase64(new TextEncoder().encode(reportHtml || "<html><body>Empty</body></html>"));

      const r = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName,
            plannerName,
            plannerCode,
            docCategory: payload.docCategory || "[03_설계제안파일]",
            fileName,
            mimeType: "text/html",
            base64Data: b64,
          }),
          redirect: "follow",
        },
        25000
      );
      const text = await r.text();
      let j;
      try {
        j = JSON.parse(text);
      } catch {
        j = { ok: r.ok, raw: text.slice(0, 300) };
      }
      return jsonResponse({ ok: Boolean(r.ok && j && j.ok !== false), fileName, driveResult: j }, 200);
    } catch (err) {
      return jsonResponse({ ok: false, message: `드라이브 원터치 저장 오류: ${err.message}` }, 502);
    }
  }

  // 3) One-Touch Unified SimpleAuth Request (/api/onetouch/auth)
  const apiKey = env && env.TILKO_API_KEY ? String(env.TILKO_API_KEY).trim() : "";
  if (!apiKey) {
    return jsonResponse(
      {
        ok: false,
        error: "CLOUDFLARE_SECRET_MISSING",
        message: "Cloudflare Workers에 TILKO_API_KEY 시크릿을 등록하면 실시간 간편인증이 즉시 활성화됩니다. (현재 텍스트·PDF 원터치 즉시설계는 바로 사용 가능)",
      },
      503
    );
  }

  const userName = String(payload.userName || "").trim();
  const birthDate = normalizeBirth(payload.birthDate);
  const phone = normalizePhone(payload.phone);
  const privateAuthType = String(payload.privateAuthType ?? "0");
  const mode = payload.mode || "nhis_all"; // "nhis_all" (1회 인증으로 진료+투약+검진 통합) | "dual" (건보+심평원 동시) | "hira"

  if (pathname === "/api/onetouch/auth") {
    if (!userName || birthDate.length !== 8 || phone.length < 10) {
      return jsonResponse({ ok: false, message: "고객명, 생년월일(6 또는 8자리), 휴대폰번호를 정확히 입력해 주세요." }, 400);
    }
    const encUser = { UserName: userName, BirthDate: birthDate, UserCellphoneNumber: phone };
    const tasks = [];
    if (mode === "nhis_all" || mode === "dual") {
      tasks.push(
        callTilkoApi(apiKey, "/api/v1.0/nhissimpleauth/simpleauthrequest", { PrivateAuthType: privateAuthType }, encUser)
          .then((res) => ({ svc: "nhis", res }))
          .catch((err) => ({ svc: "nhis", err: err.message }))
      );
    }
    if (mode === "hira" || mode === "dual") {
      tasks.push(
        callTilkoApi(apiKey, "/api/v1.0/hirasimpleauth/simpleauthrequest", { PrivateAuthType: privateAuthType }, encUser)
          .then((res) => ({ svc: "hira", res }))
          .catch((err) => ({ svc: "hira", err: err.message }))
      );
    }
    const settled = await Promise.all(tasks);
    const sessions = {};
    let anyOk = false;
    let pointBalance = null;
    const msgs = [];
    for (const item of settled) {
      if (item.res) {
        const rd = item.res.ResultData || {};
        const ok = item.res.Status === "OK" || Boolean(rd.CxId || rd.Token || rd.TxId);
        if (ok) anyOk = true;
        if (item.res.PointBalance != null) pointBalance = item.res.PointBalance;
        sessions[item.svc] = {
          CxId: rd.CxId || "",
          PrivateAuthType: rd.PrivateAuthType || privateAuthType,
          ReqTxId: rd.ReqTxId || "",
          Token: rd.Token || "",
          TxId: rd.TxId || "",
        };
        msgs.push(`${item.svc.toUpperCase()}: ${item.res.Message || (ok ? "발송완료" : "실패")}`);
      } else {
        msgs.push(`${item.svc.toUpperCase()}: ${item.err}`);
      }
    }
    return jsonResponse({
      ok: anyOk,
      mode,
      sessions,
      ageMeta: calcInsuranceAge(birthDate),
      pointBalance,
      message: anyOk
        ? "고객 휴대폰(카톡/PASS)으로 원터치 간편인증을 발송했습니다. 인증 완료 후 [원터치 통합설계 실행]을 눌러주세요."
        : msgs.join(" / "),
    });
  }

  // 4) One-Touch Full Pipeline (/api/onetouch/pipeline): Parallel Tilko Pull + Drive 4-Folder Fetch + Plan Synthesis
  if (pathname === "/api/onetouch/pipeline") {
    const sessions = payload.sessions || {};
    const encUser = { UserName: userName, BirthDate: birthDate, UserCellphoneNumber: phone };
    const tilkoResults = {};
    const errors = [];
    let latestBalance = null;

    const pullJobs = [];
    if (sessions.nhis && (sessions.nhis.CxId || sessions.nhis.Token || sessions.nhis.TxId)) {
      const pAuth = {
        CxId: sessions.nhis.CxId || "",
        PrivateAuthType: String(sessions.nhis.PrivateAuthType ?? "0"),
        ReqTxId: sessions.nhis.ReqTxId || "",
        Token: sessions.nhis.Token || "",
        TxId: sessions.nhis.TxId || "",
      };
      const nhisMap = {
        treatment: "/api/v1.0/nhissimpleauth/retrievetreatmentinjectioninformationperson",
        caredesc: "/api/v1.0/nhissimpleauth/retrievecaredesclist",
        checkup: "/api/v1.0/nhissimpleauth/ggpab003m0105",
      };
      for (const [k, ep] of Object.entries(nhisMap)) {
        pullJobs.push(
          callTilkoApi(apiKey, ep, pAuth, encUser)
            .then((r) => {
              tilkoResults[k] = r;
              if (r && r.PointBalance != null) latestBalance = r.PointBalance;
            })
            .catch((e) => errors.push(`${k}: ${e.message}`))
        );
      }
    }
    if (sessions.hira && (sessions.hira.CxId || sessions.hira.Token || sessions.hira.TxId)) {
      const pAuthH = {
        CxId: sessions.hira.CxId || "",
        PrivateAuthType: String(sessions.hira.PrivateAuthType ?? "0"),
        ReqTxId: sessions.hira.ReqTxId || "",
        Token: sessions.hira.Token || "",
        TxId: sessions.hira.TxId || "",
      };
      pullJobs.push(
        callTilkoApi(apiKey, "/api/v1.0/hirasimpleauth/hiraa050300000100", pAuthH, encUser)
          .then((r) => {
            tilkoResults.drug = r;
            if (r && r.PointBalance != null) latestBalance = r.PointBalance;
          })
          .catch((e) => errors.push(`drug: ${e.message}`))
      );
    }

    let driveFiles = [];
    if (userName) {
      pullJobs.push(
        fetchWithTimeout(
          gasUrl,
          {
            method: "POST",
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: JSON.stringify({
              action: "listCustomerFiles",
              customerName: userName,
              plannerName: payload.plannerName || "",
            }),
            redirect: "follow",
          },
          15000
        )
          .then((r) => r.json())
          .then((j) => {
            if (j && Array.isArray(j.files)) driveFiles = j.files;
          })
          .catch(() => {})
      );
    }

    await Promise.all(pullJobs);

    const plan = buildOneTouchAllCarePlan({
      ...payload,
      userName,
      birthDate,
      tilkoResults,
    });

    return jsonResponse({
      ...plan,
      pointBalance: latestBalance,
      tilkoSummary: summarizeTilkoResults(tilkoResults),
      driveFilesCount: driveFiles.length,
      driveFiles: driveFiles.slice(0, 20),
      tilkoResults,
      errors,
    });
  }

  return jsonResponse({ ok: false, message: "지원하지 않는 One-Touch 엔드포인트입니다." }, 404);
}

async function handleGasProxy(request, env, url) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
  try {
    if (request.method === "GET") {
      const action = url.searchParams.get("action") || "";
      const isPdfFetch = action === "getDriveFileBase64" || action === "listOfficialForms";
      const target = gasUrl + (url.search || "");
      const r = await fetchWithTimeout(target, { method: "GET", redirect: "follow" }, isPdfFetch ? 35000 : 20000);
      const text = await r.text();
      const trimmed = text.trim();
      if (isPdfFetch && trimmed.startsWith("{") && trimmed.endsWith("}")) {
        return new Response(trimmed, {
          status: r.ok ? 200 : r.status,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": action === "getDriveFileBase64" ? "public, max-age=300" : "no-store",
            "X-Modesty-Version": WORKER_VERSION,
            ...getDynamicCorsHeaders(),
          },
        });
      }
      try {
        return jsonResponse(JSON.parse(text), r.ok ? 200 : r.status);
      } catch {
        return jsonResponse({ ok: r.ok, raw: text.slice(0, 500) }, r.ok ? 200 : 502);
      }
    }
    if (request.method === "POST") {
      const rawBody = await request.text();
      const r = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: rawBody || "{}",
          redirect: "follow",
        },
        25000
      );
      const text = await r.text();
      try {
        return jsonResponse(JSON.parse(text), r.ok ? 200 : r.status);
      } catch {
        return jsonResponse({ ok: r.ok, raw: text.slice(0, 500) }, r.ok ? 200 : 502);
      }
    }
    return jsonResponse({ ok: false, message: "GET 또는 POST만 지원합니다." }, 405);
  } catch (err) {
    return jsonResponse({ ok: false, message: `GAS V44 프록시 오류: ${err.message}` }, 502);
  }
}


/* ============================================================================
 * MODESTY V88.4 — UNIFIED CUSTOMER DRIVE SYNC + SELF-EDITABLE KB + SAFE AI CHAT
 * ============================================================================ */

function decodeBase64Utf8(b64Str) {
  try {
    const bin = atob(String(b64Str || "").replace(/\s+/g, ""));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder("utf-8").decode(bytes);
  } catch (_e) {
    return "";
  }
}

async function fetchLatestGasJsonFile(gasUrl, customerName, fileMatchFn) {
  const listRes = await fetchWithTimeout(
    gasUrl,
    {
      method: "POST",
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify({ action: "listCustomerFiles", customerName }),
      redirect: "follow",
    },
    15000
  ).catch(() => null);
  const listJson = listRes ? await listRes.json().catch(() => ({ ok: false, files: [] })) : { ok: false, files: [] };
  const files = Array.isArray(listJson.files) ? listJson.files : [];
  const candidates = files.filter((f) => {
    const fn = String((f && (f.fileName || f.origName || f.name)) || "");
    return fileMatchFn ? fileMatchFn(fn, f) : fn.endsWith(".json");
  });
  if (!candidates.length) {
    return { ok: true, found: false, data: null, files };
  }
  candidates.sort((a, b) => String(b.savedAt || b.updatedAt || "").localeCompare(String(a.savedAt || a.updatedAt || "")));
  const target = candidates[0];
  const fid = target.fileId || target.id;
  if (!fid) return { ok: true, found: false, data: null, files };

  const dlRes = await fetchWithTimeout(
    `${gasUrl}?action=getDriveFileBase64&fileId=${encodeURIComponent(fid)}`,
    { method: "GET", redirect: "follow" },
    15000
  ).catch(() => null);
  const dlJson = dlRes ? await dlRes.json().catch(() => null) : null;
  const rawB64 = dlJson && (dlJson.base64 || dlJson.data || dlJson.fileData);
  if (!rawB64) return { ok: true, found: false, data: null, files };
  try {
    const parsed = JSON.parse(decodeBase64Utf8(rawB64));
    return { ok: true, found: true, data: parsed, file: target, files };
  } catch (_e) {
    return { ok: true, found: false, data: null, files };
  }
}

async function handleDriveHubRoute(request, env) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
  try {
    if (request.method === "GET") {
      const u = new URL(request.url);
      const act = u.searchParams.get("action") || "ping";
      const r = await fetchWithTimeout(`${gasUrl}?action=${encodeURIComponent(act)}`, { method: "GET", redirect: "follow" }, 18000);
      const j = await r.json().catch(() => ({ ok: false, message: "드라이브 응답 파싱 오류" }));
      return jsonResponse(j, 200);
    }
    const body = await request.json().catch(() => ({}));
    const allowed = new Set([
      "ping", "list", "scanAndSyncExistingDrive", "bulkUpsert", "upsertCustomer",
      "deleteCustomer", "listCustomerFiles", "uploadFile", "deleteFile",
      "loadAutoCalendarLedger", "upsertAutoCalendarItem", "deleteAutoCalendarItem",
      "uploadOfficialForm", "saveMasterConfig", "loadMasterConfig", "uploadCustomerFile", "listPromoMonths", "listDecMaterials", "listCommissionTables", "loadDesignWorkboard", "syncDesignWorkboard", "savePortalConfig", "loadPortalConfig"
    ]);
    const act = String(body.action || "list").trim();
    if (!allowed.has(act)) {
      return jsonResponse({ ok: false, message: `허용되지 않은 드라이브 액션: ${act}` }, 400);
    }
    const r = await fetchWithTimeout(
      gasUrl,
      {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify(body),
        redirect: "follow",
      },
      25000
    );
    const j = await r.json().catch(() => ({ ok: false, message: "구글 드라이브 서버 응답 형식 오류" }));
    return jsonResponse(j, 200);
  } catch (err) {
    return jsonResponse({ ok: false, message: `구글 드라이브 통신 오류: ${err.message}` }, 502);
  }
}

function stripPiiForAi(text) {
  let s = String(text || "");
  s = s.replace(/\b01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}\b/g, "[연락처보호]");
  s = s.replace(/\b\d{6}[-\s]?[1-4]\d{6}\b/g, "[주민번호보호]");
  s = s.replace(/\b(19|20)\d{2}[.\-/]\d{1,2}[.\-/]\d{1,2}\b/g, (m) => m);
  return s;
}

async function handleCustomerSyncRoute(request, env, pathname) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
  try {
    
    // [V88.6] Universal Dynamic Rules Master Sync (/api/customer/rules-save & /api/customer/rules-load)
    // Stores live-editable Industry Limits (업계한도), Monthly Materials (이달의자료), FCPA Compliance (금소법), and Standards (기준·방식)
    if (pathname === "/api/customer/rules-save" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const rulesPayload = JSON.stringify({
        version: "V88.6",
        updatedAt: new Date().toISOString(),
        rules: body.rules || {},
      }, null, 2);
      const b64 = btoa(unescape(encodeURIComponent(rulesPayload)));
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName: "_MODESTY_UNIVERSAL_RULES",
            fileName: "_MODESTY_DYNAMIC_RULES_V886.json",
            mimeType: "application/json",
            fileData: b64,
          }),
          redirect: "follow",
        },
        20000
      ).catch(() => null);
      const gasJson = gasRes ? await gasRes.json().catch(() => ({ ok: gasRes.ok })) : { ok: false };
      return jsonResponse({ ok: true, version: "V88.6", fileName: "_MODESTY_DYNAMIC_RULES_V886.json", driveResult: gasJson }, 200);
    }

    if (pathname === "/api/customer/rules-load") {
      const res = await fetchLatestGasJsonFile(gasUrl, "_MODESTY_UNIVERSAL_RULES", (fn) => fn.includes("_MODESTY_DYNAMIC_RULES"));
      return jsonResponse({
        ok: true,
        found: res.found,
        rules: (res.data && res.data.rules) || null,
        updatedAt: (res.data && res.data.updatedAt) || null,
        files: res.files,
      }, 200);
    }

    // [V88.6] Folder Bulk Upload Auto-Classification Index (/api/customer/folder-batch)
    if (pathname === "/api/customer/folder-batch" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const plannerId = String(body.plannerId || "default").replace(/[^a-zA-Z0-9_-]/g, "");
      const customers = body.customers || {};
      const b64 = btoa(unescape(encodeURIComponent(JSON.stringify({
        version: "V88.6",
        plannerId,
        updatedAt: new Date().toISOString(),
        customerCount: Object.keys(customers).length,
        customers,
      }, null, 2))));
      const fileName = `_MODESTY_FOLDER_BATCH_${plannerId}.json`;
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName: `_VAULT_INDEX_${plannerId}`,
            plannerId,
            fileName,
            mimeType: "application/json",
            fileData: b64,
          }),
          redirect: "follow",
        },
        20000
      ).catch(() => null);
      return jsonResponse({ ok: true, version: "V88.6", fileName, customerCount: Object.keys(customers).length, synced: Boolean(gasRes && gasRes.ok) }, 200);
    }

    // [V88.6] Per-Planner UI Profile Sync (/api/customer/profile)
    if (pathname === "/api/customer/profile" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const plannerId = String(body.plannerId || "default").replace(/[^a-zA-Z0-9_-]/g, "");
      const profile = body.profile || {};
      const b64 = btoa(unescape(encodeURIComponent(JSON.stringify({ version: "V88.6", plannerId, updatedAt: new Date().toISOString(), profile }, null, 2))));
      const fileName = `_MODESTY_PLANNER_PROFILE_${plannerId}.json`;
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName: `_PLANNER_PROFILE_${plannerId}`,
            plannerId,
            fileName,
            mimeType: "application/json",
            fileData: b64,
          }),
          redirect: "follow",
        },
        15000
      ).catch(() => null);
      return jsonResponse({ ok: true, plannerId, fileName, synced: Boolean(gasRes && gasRes.ok) }, 200);
    }

    if (pathname === "/api/customer/sync" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const plannerId = String(body.plannerId || "default").replace(/[^a-zA-Z0-9_-]/g, "");
      const customerName = String(body.customerName || "미지정고객").trim();
      const snapshot = body.snapshot || {};
      const payloadJson = JSON.stringify({
        version: "V88.4",
        plannerId,
        customerName,
        updatedAt: new Date().toISOString(),
        snapshot,
      }, null, 2);
      const b64 = btoa(unescape(encodeURIComponent(payloadJson)));
      const fileName = `_MODESTY_SYNC_${plannerId}_${customerName}.json`;
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName,
            plannerId,
            fileName,
            mimeType: "application/json",
            fileData: b64,
          }),
          redirect: "follow",
        },
        20000
      );
      const gasJson = await gasRes.json().catch(() => ({ ok: gasRes.ok }));
      return jsonResponse({ ok: true, synced: true, fileName, driveResult: gasJson }, 200);
    }

    if (pathname === "/api/customer/load") {
      const urlObj = new URL(request.url);
      let customerName = urlObj.searchParams.get("customerName") || "";
      let plannerId = urlObj.searchParams.get("plannerId") || "";
      if (request.method === "POST") {
        const b = await request.json().catch(() => ({}));
        customerName = b.customerName || customerName;
        plannerId = b.plannerId || plannerId;
      }
      const res = await fetchLatestGasJsonFile(
        gasUrl,
        customerName,
        (fn) => fn.includes("_MODESTY_SYNC_") && fn.endsWith(".json")
      );
      return jsonResponse({
        ok: true,
        customerName,
        plannerId,
        foundSnapshot: res.found,
        snapshot: (res.data && res.data.snapshot) || null,
        updatedAt: (res.data && res.data.updatedAt) || null,
        drive: { ok: true, files: res.files },
      }, 200);
    }

    return jsonResponse({ ok: false, message: "지원하지 않는 고객 동기화 경로입니다." }, 404);
  } catch (err) {
    return jsonResponse({ ok: false, message: `고객 드라이브 동기화 오류: ${err.message}` }, 502);
  }
}

async function handleKbRoute(request, env, pathname) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
  try {
    if (pathname === "/api/kb/save" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const kbPayload = JSON.stringify({
        version: "V88.4",
        updatedAt: new Date().toISOString(),
        notice: String(body.notice || ""),
        promos: String(body.promos || ""),
        underwriting: String(body.underwriting || ""),
        aiGuide: String(body.aiGuide || ""),
        gatePin: String(body.gatePin || "6500"),
      }, null, 2);
      const b64 = btoa(unescape(encodeURIComponent(kbPayload)));
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({
            action: "uploadFile",
            customerName: "_MODESTY_ADMIN_KB",
            fileName: "_MODESTY_KB_MASTER.json",
            mimeType: "application/json",
            fileData: b64,
          }),
          redirect: "follow",
        },
        20000
      );
      const gasJson = await gasRes.json().catch(() => ({ ok: gasRes.ok }));
      return jsonResponse({ ok: true, saved: true, drive: gasJson }, 200);
    }
    if (pathname === "/api/kb/load") {
      const res = await fetchLatestGasJsonFile(gasUrl, "_MODESTY_ADMIN_KB", (fn) => fn.includes("_MODESTY_KB_MASTER"));
      return jsonResponse({
        ok: true,
        found: res.found,
        kb: res.data || null,
        files: res.files,
      }, 200);
    }
    return jsonResponse({ ok: false, message: "지원하지 않는 KB 경로입니다." }, 404);
  } catch (err) {
    return jsonResponse({ ok: false, message: `지식베이스 동기화 오류: ${err.message}` }, 502);
  }
}




function parseProposalTextLocally(rawText, fileName) {
  const txt = String(rawText || "");
  const insurers = [
    "DB손해보험","DB손보","삼성화재","현대해상","메리츠화재","KB손해보험","KB손보","한화손해보험","한화손보",
    "흥국화재","롯데손해보험","NH농협손해보험","농협손보","하나손해보험","라이나손해보험","AIG손해보험",
    "라이나생명","삼성생명","한화생명","교보생명","신한라이프","동양생명","흥국생명","KB라이프","미래에셋생명","메트라이프","AIA생명","푸본현대생명"
  ];
  let insurer = "기타보험사";
  for (const ins of insurers) {
    if (fileName.includes(ins) || txt.slice(0, 1500).includes(ins)) {
      insurer = ins.replace("손해보험", "손보");
      break;
    }
  }
  const payMatch = txt.match(/(\d{1,2}년\s*납)/);
  const matMatch = txt.match(/(\d{2,3}세\s*만기|종신)/);
  const isRenewal = /갱신형|\d{1,2}년\s*갱신/.test(txt.slice(0, 2500));

  const catRules = [
    ["일반암진단", /일반암|암진단|통합암/],
    ["유사암진단", /유사암|소액암|갑상선암|기타피부암|제자리암|경계성종양/],
    ["암주요치료", /암주요치료|암특정치료|비급여.*암치료|하이클래스암/],
    ["중입자방사선항암", /중입자|양성자|표적항암|면역항암|항암방사선|항암약물/],
    ["뇌혈관진단", /뇌혈관질환진단|뇌졸중진단|뇌출혈진단/],
    ["허혈성심장진단", /허혈성심장|급성심근경색/],
    ["뇌심매회수술", /뇌혈관.*수술|허혈성.*수술|심장.*수술|2대.*수술|관혈수술|비관혈수술/],
    ["혈전용해치료", /혈전용해|혈전제거/],
    ["질병1~5종수술", /1~5종|1-5종|1~8종|종수술|질병수술비|상해수술비/],
    ["N대질병수술", /\d{1,3}대.*수술|5대기관.*수술|특정질병수술|다빈도.*수술|용종/],
    ["상급종합질병수술", /상급종합.*수술/],
    ["급성기비갱신간병인", /간병인|간호간병/],
    ["질병상해후유장해", /후유장해/],
    ["일상생활배상책임", /일상생활배상|가족일상|일배책/],
    ["골절화상진단", /골절|화상/],
    ["운전자3대핵심", /교통사고처리|변호사선임|벌금|자동차사고부상/],
    ["치매간병", /치매|장기요양/],
    ["실손의료비", /실손의료|질병입원의료|질병통원의료/]
  ];

  const riders = [];
  const seen = new Set();
  const lines = txt.split(/\r?\n/).map(l => l.trim()).filter(l => l.length >= 4);
  for (const line of lines) {
    let matchedCat = "";
    for (const [cat, reKw] of catRules) {
      if (reKw.test(line)) { matchedCat = cat; break; }
    }
    if (!matchedCat) continue;
    let amtMan = 0;
    const mUk = line.match(/(\d+(?:\.\d+)?)\s*억/);
    const mChun = line.match(/(\d+(?:,\d{3})*)\s*천만/);
    const mMan = line.match(/(\d+(?:,\d{3})*)\s*만\s*원?/);
    if (mUk) amtMan = Math.round(parseFloat(mUk[1]) * 10000);
    else if (mChun) amtMan = parseInt(mChun[1].replace(/,/g, ""), 10) * 1000;
    else if (mMan) amtMan = parseInt(mMan[1].replace(/,/g, ""), 10);
    if (amtMan <= 0) continue;

    let prem = 0;
    const mWon = line.match(/(\d{1,3}(?:,\d{3})+)\s*원?\s*$/);
    if (mWon) prem = parseInt(mWon[1].replace(/,/g, ""), 10);

    const cleanName = line.replace(/\d+(?:,\d{3})*\s*(억|천만|만원|만|원).*$/, "").trim().slice(0, 60) || matchedCat;
    const key = cleanName + "|" + amtMan;
    if (seen.has(key)) continue;
    seen.add(key);
    riders.push({
      rawName: cleanName,
      stdCat: matchedCat,
      amountMan: amtMan,
      premium: prem,
      isMandatory: /기본계약|일반상해사망/.test(cleanName),
    });
    if (riders.length >= 45) break;
  }

  let totalPrem = 0;
  const mTot = txt.match(/(?:합계보험료|보장보험료|초회보험료|월\s*납입보험료)[^\d]{0,20}(\d{1,3}(?:,\d{3})+)\s*원?/);
  if (mTot) totalPrem = parseInt(mTot[1].replace(/,/g, ""), 10);
  else totalPrem = riders.reduce((s, r) => s + (r.premium || 0), 0);

  return {
    insurer,
    productName: fileName.replace(/\.[^.]+$/, ""),
    payTerm: payMatch ? payMatch[1].replace(/\s+/g, "") : "20년납",
    maturity: matMatch ? matMatch[1].replace(/\s+/g, "") : "90세만기",
    monthlyPremium: totalPrem,
    isRenewal,
    riders,
  };
}

function parseExistingTextLocally(rawText, fileName) {
  const txt = String(rawText || "");
  const insurers = [
    "DB손해보험","DB손보","삼성화재","현대해상","메리츠화재","KB손해보험","KB손보","한화손해보험","한화손보",
    "흥국화재","롯데손해보험","NH농협손해보험","하나손해보험","라이나손해보험","AIG손해보험",
    "라이나생명","삼성생명","한화생명","교보생명","신한라이프","동양생명","흥국생명","KB라이프","미래에셋생명","메트라이프","AIA생명","푸본현대생명"
  ];
  const policies = [];
  const lines = txt.split(/\r?\n/).map(s => s.trim()).filter(Boolean);
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const foundIns = insurers.find(ins => line.includes(ins));
    if (!foundIns) continue;
    const windowTxt = lines.slice(i, i + 5).join(" ");
    const mPrem = windowTxt.match(/(\d{2,3},\d{3}|\d{1,3},\d{3},\d{3})\s*원?/);
    const prem = mPrem ? parseInt(mPrem[1].replace(/,/g, ""), 10) : 0;
    const isRen = /갱신/.test(windowTxt);
    const payMatch = windowTxt.match(/(\d{1,2}년납\s*\d{2,3}세만기|\d{1,2}년갱신|종신)/);
    policies.push({
      insurer: foundIns.replace("손해보험", "손보"),
      productName: line.replace(foundIns, "").trim().slice(0, 48) || (foundIns + " 보유계약"),
      payTerm: payMatch ? payMatch[1] : (isRen ? "갱신형" : "비갱신"),
      monthlyPremium: prem,
      isRenewal: isRen,
      waiver: /납입면제/.test(windowTxt),
      coverageSummary: windowTxt.slice(0, 110),
    });
    if (policies.length >= 20) break;
  }
  if (!policies.length) {
    const p = parseProposalTextLocally(txt, fileName);
    policies.push({
      insurer: p.insurer,
      productName: p.productName,
      payTerm: p.payTerm + " " + p.maturity,
      monthlyPremium: p.monthlyPremium,
      isRenewal: p.isRenewal,
      waiver: true,
      coverageSummary: p.riders.slice(0, 6).map(r => `${r.rawName} ${r.amountMan}만`).join(", ") || "문서 추출 완료",
    });
  }
  return policies;
}

async function handleExistingParseRoute(request, env) {
  if (request.method !== "POST") {
    return jsonResponse({ ok: false, message: "POST 요청만 지원합니다." }, 405);
  }
  const body = await request.json().catch(() => ({}));
  const rawText = stripPiiForAi(String(body.rawText || "").slice(0, 28000));
  const fileName = stripPiiForAi(String(body.fileName || "기존증권.pdf").slice(0, 120));
  if (!rawText || rawText.trim().length < 15) {
    return jsonResponse({ ok: false, message: "파싱할 기존 증권 텍스트가 부족합니다." }, 400);
  }
  const apiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY || env.GEMINI_KEY);
  if (!apiKey) {
    return jsonResponse({ ok: true, mode: "local_regex_parser", policies: parseExistingTextLocally(rawText, fileName) }, 200);
  }
  const sysPrompt = [
    "당신은 한국 보험 기존 증권·내보험다보여·보장분석 PDF 텍스트를 계약 리스트 JSON으로 구조화하는 파서입니다.",
    "반드시 순수 JSON 객체 하나만 출력하세요. 마크다운 코드블록(```) 금지.",
    '출력 스키마: {"policies":[{"insurer":"보험사명","productName":"상품명","payTerm":"예:20년납 90세만기 또는 10년갱신","monthlyPremium":34359,"isRenewal":false,"waiver":true,"coverageSummary":"핵심담보 요약(예: 일반암 2000만, 뇌출혈, 3세대 실손 등)"}]}',
    "월 보험료가 문서에 없으면 monthlyPremium을 0으로, 세부담보가 안 보이면 coverageSummary에 '미확인'을 포함하세요."
  ].join("\n");

  const payload = {
    system_instruction: { parts: [{ text: sysPrompt }] },
    contents: [{ role: "user", parts: [{ text: "[파일명] " + fileName + "\n\n[기존 증권/보장분석 텍스트]\n" + rawText }] }],
    generationConfig: { temperature: 0.1, maxOutputTokens: 2200, responseMimeType: "application/json" }
  };

  const models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"];
  let lastErr = "";
  for (const model of models) {
    try {
      const resp = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }
      );
      if (!resp.ok) { lastErr = `${model}:${resp.status}`; continue; }
      const data = await resp.json();
      const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
      const cleaned = txt.replace(/^```json\s*/i, "").replace(/```\s*$/, "").trim();
      const parsed = JSON.parse(cleaned);
      return jsonResponse({ ok: true, model, policies: parsed.policies || [] }, 200);
    } catch (e) {
      lastErr = `${model}:${e && e.message ? e.message : String(e)}`;
    }
  }
  return jsonResponse({ ok: true, mode: "local_regex_fallback", note: lastErr, policies: parseExistingTextLocally(rawText, fileName) }, 200);
}

async function handleProposalParseRoute(request, env) {
  if (request.method !== "POST") {
    return jsonResponse({ ok: false, message: "POST 요청만 지원합니다." }, 405);
  }
  const body = await request.json().catch(() => ({}));
  const rawText = stripPiiForAi(String(body.rawText || "").slice(0, 28000));
  const fileName = stripPiiForAi(String(body.fileName || "제안서.pdf").slice(0, 120));
  if (!rawText || rawText.trim().length < 20) {
    return jsonResponse({ ok: false, message: "파싱할 제안서 텍스트가 부족합니다." }, 400);
  }

  const apiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY || env.GEMINI_KEY);
  if (!apiKey) {
    return jsonResponse({ ok: true, mode: "local_regex_parser", parsed: parseProposalTextLocally(rawText, fileName) }, 200);
  }

  const sysPrompt = [
    "당신은 한국 보험 가입제안서 PDF 텍스트를 정밀 JSON으로 구조화하는 파서입니다.",
    "반드시 순수 JSON 객체 하나만 출력하세요. 마크다운 코드블록(```)을 붙이지 마세요.",
    "출력 스키마:",
    '{"insurer":"보험사명","productName":"상품명","payTerm":"예:20년납","maturity":"예:90세만기","monthlyPremium":123450,"isRenewal":false,"riders":[{"rawName":"원문특약명","stdCat":"표준카테고리","amountMan":3000,"premium":12500,"isMandatory":false}]}',
    "표준카테고리(stdCat)는 반드시 다음 중 가장 가까운 하나로 매핑:",
    "일반암진단, 유사암진단, 암주요치료, 중입자방사선항암, 뇌혈관진단, 허혈성심장진단, 뇌심매회수술, 혈전용해치료, 질병1~5종수술, N대질병수술, 상급종합질병수술, 급성기비갱신간병인, 질병상해후유장해, 일상생활배상책임, 골절화상진단, 운전자3대핵심, 치매간병, 실손의료비, 기타연계담보"
  ].join("\n");

  const payload = {
    system_instruction: { parts: [{ text: sysPrompt }] },
    contents: [{ role: "user", parts: [{ text: "[파일명] " + fileName + "\n\n[제안서 텍스트]\n" + rawText }] }],
    generationConfig: { temperature: 0.1, maxOutputTokens: 2400, responseMimeType: "application/json" }
  };

  const models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"];
  let lastErr = "";
  for (const model of models) {
    try {
      const resp = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }
      );
      if (!resp.ok) {
        lastErr = `${model}:${resp.status}`;
        continue;
      }
      const data = await resp.json();
      const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
      const cleaned = txt.replace(/^```json\s*/i, "").replace(/```\s*$/, "").trim();
      const parsed = JSON.parse(cleaned);
      return jsonResponse({ ok: true, model, parsed }, 200);
    } catch (e) {
      lastErr = `${model}:${e && e.message ? e.message : String(e)}`;
    }
  }
  return jsonResponse({ ok: true, mode: "local_regex_fallback", note: lastErr, parsed: parseProposalTextLocally(rawText, fileName) }, 200);
}


const MONTHLY_MD_SPEC_2612_SUMMARY = [
  "[2026.12 더금융서비스 MD's Spec & Pick 핵심 DB (기준일 26.12.02 / 26.11.30, 사내교육용)]",
  "1. 12월 마감·절판 & 2027.01 제도변화:",
  "- 금감원 2027.01 비경증 정액담보(관절·척추, 비중증 1~5종, 통합치료비, 정액검사비) 한도 축소 예정 (27.03 중증 확대 예고)",
  "- 라이나생명: 5종수술(연1회한), 3.2.5 어무디 갱신, 5.10.5 무감액 수술 ~12.31 종료 / 통합제경 2천·레켐비 3,500 12월한",
  "- 한화생명: 치매담은간병플러스 & 밸류플러스보장보험 2.0 1월 판매중지 예정 / 5세대 실손전환 무관디(3만원대)",
  "- NH농협손보: 5.10.5 굿플러스 · 헤아림 3.10.10 27년 1월 판매종료 / 첫만남·고향기부제 할인 삭제 / 간편실손 인상 예정",
  "- 삼성생명 하반기 Best 인수플랜(~12.31 암/대장용종/뇌심 PASS) 종료 / 미래에셋 인수상향 이벤트(~12.31 방사선 7천·간병인 20만) 종료",
  "2. 3대질병진단비 최저가 TOP3 (40세 남, 20년납 100세만기 납면형, 암/뇌/심 1천+유사암 2백):",
  "- 손보 일반: DB손보 청춘어람+ 36,250원 > 농협손보 NH5N5 37,690원 > KB손보 5.10.10 Young+ 38,918원",
  "- 손보 건강고지(10년): DB손보 25,320원 > 농협손보 26,230원 > 메리츠화재 28,034원",
  "- 손보 간편 355: 농협손보 NH헤아림355 39,336원 > 롯데손보 3N5 42,970원 > DB손보 43,760원",
  "- 손보 초경증(3.10.5): 롯데손보 3.N.10 34,150원 > 농협손보 NH뉴헤아림 35,735원 > DB손보 39,470원",
  "- 생보 일반: KB라이프 딱좋은0540 28,162원 > 흥국생명 다사랑V2 29,910원 > 메트라이프 360 30,480원",
  "- 생보 간편 355: KB라이프 3N5딱좋은 28,777원 > 신한라이프 원(ONE) 31,076원 > KDB생명 라이프핏 34,966원",
  "- 생보 초경증(3.10.5): KB라이프 26,005원 > KDB생명 32,482원 > 한화생명 32,880원",
  "3. 단기납종신 10년차 환급률 TOP (40세 남 일반):",
  "- 5년납: 메트라이프 달러Plus 124.9% > KB라이프 약속플러스 121.0% > ABL·하나·신한·푸본·동양 각 120.5% > IM 120.4% > 메트 원화 120.3%",
  "- 7년납: 메트라이프 달러Plus 124.8% > 처브 New수(체감) 120.0% > 동양·처브·ABL·하나·신한·라이나·푸본 각 117.6%",
  "- 10년납: 메트라이프 달러Plus 120.8% > 동양(체감) 117.3% > NH농협 투스텝 117.1% > 처브(체감) 116.0% > 하나·라이나·동양·신한 각 113.5%",
  "4. 경영인정기 10년차 환급률 (40세 남 90세만기 전기납 1억): 푸본현대 MAX경영인 탑픽Ⅱ 95.8%(간편 96.0%) > 메트라이프 달러 94.9% > 신한 위너스 93.7% > NH농협 행복한NH 93.5% > KB라이프 93.1% > DB 92.2% > 한화 91.0%",
  "5. 2026.12 공시이율: 연금보험 삼성 2.67% > 한화 2.59% > 교보 2.58% > 푸본 2.55% > IBK 2.54% > 신한 2.52% / 연금저축 KDB 3.50% > 삼성 2.65% > NH농협 2.37%",
  "6. 특화 포인트: 분리심사(미래에셋·현대해상 내몸엔N·NH농협손보·하나손보), 고고당 할인(신한 라이트원 3.10.5 최대 18% 할인·하나손보 5N5·NH농협생명 고당대통), 간병인(현대·한화손보·미래에셋 20만, KB 15만), 암 비통치(롯데 2억·KB 1억·메리츠 순통치 연1.3억·삼성 중입자 1억)"
].join("\n");

function buildLocalModestyAiAnswer(rawQuestion, rawDirectory, rawUnderwriting, kb, custSummary) {
  const q = String(rawQuestion || "").trim();
  const ql = q.toLowerCase().replace(/\s+/g, "");
  const lines = [];

  // 1) Strict Role-Separated Internal Contacts (never mix 총무 / 대표 / 총괄이사 / 설매)
  if (/총무/.test(q)) {
    return [
      "📞 **[MODESTY 지점 총무 연락처]**",
      "• **오승령 총무**: `070-4607-3317` (수납 · 청약확정 · 배서 · 전산 · 서류 접수)",
      "",
      "※ 지점 총무 번호가 변경된 경우 좌측 메뉴 **[설매 연락처 · 업계한도]**에서 바로 수정할 수 있습니다."
    ].join("\n");
  }
  if (/총괄이사|오중석/.test(q) && /(번호|연락|전화|카톡)/.test(q)) {
    return "📞 **[MODESTY 사업부 총괄이사]**\n• **오중석 총괄이사**: `010-4450-5048`";
  }
  if (/정해주|대표번호|대표님/.test(q) && /(번호|연락|전화|카톡)/.test(q)) {
    return "📞 **[MODESTY 지점 대표]**\n• **정해주 대표**: `010-5510-7736`";
  }

  // 2) Specific Insurer Manager lookup (NO wildcard '번호' -> '010'!)
  const insurerAliases = [
    ["디비", "DB"], ["db", "DB"], ["동부", "DB"],
    ["삼성화재", "삼성화재"], ["삼성생명", "삼성생명"], ["삼성", "삼성"],
    ["현대해상", "현대"], ["현대", "현대"],
    ["메리츠", "메리츠"], ["kb손", "KB손"], ["kb라", "KB라"], ["kb", "KB"],
    ["한화손", "한화손"], ["한화생", "한화생"], ["한화", "한화"],
    ["흥국화재", "흥국화재"], ["흥국생명", "흥국생명"], ["흥국", "흥국"],
    ["롯데", "롯데"], ["농협", "농협"], ["nh", "농협"],
    ["라이나손", "라이나손"], ["라이나생", "라이나생"], ["라이나", "라이나"],
    ["동양", "동양"], ["교보", "교보"], ["신한", "신한"], ["미래에셋", "미래에셋"],
    ["메트라이프", "메트라이프"], ["푸본", "푸본"], ["aia", "AIA"], ["aig", "AIG"],
    ["abl", "ABL"], ["kdb", "KDB"], ["하나손", "하나손"], ["하나생", "하나생"], ["하나", "하나"],
    ["손해사정", "손해사정"]
  ];

  const dirLines = String(rawDirectory || "").split(/\r?\n/).map(s => s.trim()).filter(Boolean);
  const matchedDir = [];
  for (const [alias, key] of insurerAliases) {
    if (ql.includes(alias)) {
      for (const dl of dirLines) {
        if (dl.toLowerCase().includes(key.toLowerCase()) || dl.toLowerCase().includes(alias)) {
          if (!matchedDir.includes(dl)) matchedDir.push(dl);
        }
      }
      if (matchedDir.length >= 6) break;
    }
  }
  if (/전산/.test(q) && !/(화재|손보|생명|라이프)/.test(q)) {
    const ambigBrand = ['삼성', '한화', '흥국', 'KB', 'DB', 'NH', '농협', '하나'].find(b => q.includes(b.toLowerCase()));
    if (ambigBrand) {
      const brandHits = dirLines.filter(l => l.toLowerCase().includes(ambigBrand.toLowerCase()));
      return [
        `💻 **[${ambigBrand} GA 영업전산 확인]**`,
        `고객용 홈페이지가 아닌 **설계사용 GA 전산** 기준으로 **${ambigBrand}화재(손보)**와 **${ambigBrand}생명(생보)** 중 어느 쪽 전산을 찾으시나요?`,
        ...(brandHits.length ? ['', '📋 **전산 등록 내역:**', ...brandHits.slice(0, 6).map(l => '• ' + l.replace(/^[-•*]\s*/, ''))] : ['', '※ 원수사별 전산 주소·인콜은 좌측 **[원수사 설매 · 연락처]**에서 바로 열 수 있습니다.'])
      ].join('\n');
    }
  }
  if (matchedDir.length > 0 && /(번호|연락|매니저|설매|전화|인콜|전산|담당|카톡)/.test(q)) {
    lines.push("📞 **[해당 보험사·업무 연락처 조회 결과]**");
    matchedDir.slice(0, 6).forEach(m => lines.push("• " + m));
    lines.push("\n※ 번호 수정·추가는 좌측 메뉴 **[설매 연락처 · 업계한도]**에서 바로 가능합니다.");
    return lines.join("\n");
  }

  // 3) 2026.12 MD's Spec & Pick / Underwriting instant fallback (used when Gemini API is unavailable or slow)
  if (/(12월\s*마감|절판|판매중지|제도변화|3대\s*진단비|3대질병|단기납|경영인정기|공시이율|분리심사|고고당)/.test(q)) {
    return "📘 **[2026.12 더금융 MD's Spec & Pick 핵심 요약]**\n" + MONTHLY_MD_SPEC_2612_SUMMARY;
  }

  return "";
}

async function handleAiChatRoute(request, env) {
  if (request.method !== "POST") {
    return jsonResponse({ ok: false, message: "POST 요청만 지원합니다." }, 405);
  }
  const body = await request.json().catch(() => ({}));
  const rawQuestion = String(body.question || "").trim();
  if (!rawQuestion) {
    return jsonResponse({ ok: false, message: "질문을 입력해 주세요." }, 400);
  }
  const clientMode = Boolean(body.clientMode);
  const kb = body.kb || {};
  const custSummary = body.customerSummary || {};
  const rawDirectory = String(body.directoryContext || "").slice(0, 4500);
  const rawUnderwriting = String(body.underwritingContext || "").slice(0, 3500);
  const safeQuestion = stripPiiForAi(rawQuestion);

  // V90.15: 1차 MODESTY 내부 실무 DB 즉시 응답 (외부 API 리전 차단 무관 0.05초 응답)
  const instantLocal = buildLocalModestyAiAnswer(rawQuestion, rawDirectory, rawUnderwriting, kb, custSummary);
  if (instantLocal && /(번호|연락|매니저|설매|전화|인콜|전산|총무|담당)/.test(rawQuestion)) {
    return jsonResponse({ ok: true, mode: 'modesty_local_instant', answer: instantLocal }, 200);
  }

  const apiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY || env.GEMINI_KEY);
  if (!apiKey) {
    return jsonResponse({
      ok: true,
      mode: "kb_fallback",
      answer:
        "현재 Cloudflare Worker 환경변수에 GEMINI_API_KEY가 아직 등록되지 않아 자체 지식베이스 안내 모드로 응답합니다.\n\n" +
        "• Cloudflare 대시보드 → Workers → modesty-engine → Settings → Variables and Secrets → GEMINI_API_KEY 추가 후 바로 AI 질의응답이 활성화됩니다.\n" +
        (kb.promos ? "\n[등록된 이달의 시책·소식지]\n" + String(kb.promos).slice(0, 400) : ""),
    }, 200);
  }

  const systemInstruction = [
    "당신은 (주)더금융서비스 MODESTY 사업부의 보험 실무 AI 어시스턴트입니다.",
    "반드시 아래 제공된 [자체 등록 최신 지식베이스], [MODESTY 사내 업무 연락처·매니저 디렉토리], [12월 원수사 인수지침], [비식별 고객 요약]에 근거해서 답변하세요.",
    "설계사가 총무·지점장·손해사정·원수사 매니저 번호를 물어보면 [MODESTY 사내 업무 연락처·매니저 디렉토리]에서 정확히 찾아 이름·직책·연락처를 바로 알려주세요. (고객 실명·개인연락처는 절대 출력 금지)",
    "설계사가 '삼성전산'처럼 보험사 전산을 물으면 일반 고객용 홈페이지가 아니라 등록된 GA 영업전산·인콜·설매 기준으로 답변하세요. 삼성·한화·흥국·KB·DB·NH처럼 손보와 생보가 둘 다 있는 보험사를 구분 없이 물으면 둘을 명확히 구분해 안내하거나 '손보 전산과 생보 전산 중 어느 쪽을 찾으시나요?'라고 되물으세요. 디렉토리에 없는 전산 주소는 임의로 추측하지 마세요.",
    "지식베이스에 없는 특정 보험사의 최신 시책·인수지침·판매중지 여부는 절대 추측하거나 지어내지 말고, '자체 업데이트 센터 또는 원수사 사전심사(설매)에서 최신 기준을 확인하세요'라고 안내하세요.",
    "외부 블로그·인스타그램·타조직 심의필 자료는 시장 트렌드 및 비교 참고용으로만 활용하고, 최종 고지·심의 문구는 반드시 당사((주)더금융서비스) 금소법 기준을 최우선으로 적용하세요. 타사 등록번호나 심의필 번호를 그대로 안내하지 마세요.",
    "고지·인수 통과 여부는 단정 짓지 말고, 추가 확인 필요 항목(조직검사 결과, 최근 3개월 재검 여부 등)과 '신계약 최종 승낙 전 선해지 절대 금지' 원칙을 함께 안내하세요.",
    clientMode
      ? "현재 [고객화면 모드]입니다. 시책, 수수료, 환수, 설매, 대표 컨트롤타워 등 내부 영업 용어를 절대 언급하지 말고 고객 눈높이로만 친절하고 쉽게 설명하세요."
      : "현재 [설계사 실무 모드]입니다. 핵심 결론부터 간결하게 답하고 바로 복사할 멘트나 실행 단계를 제시하세요.",
  ].join("\n");

  const contextBlock = [
    MONTHLY_MD_SPEC_2612_SUMMARY,
    "",
    "[자체 등록 최신 지식베이스]",
    kb.notice ? "- 공지: " + stripPiiForAi(kb.notice) : "",
    kb.marketIntelSummary ? "- 이달의 블로그·타조직심의필·인스타 자동학습 요약: " + stripPiiForAi(kb.marketIntelSummary) : "",
    kb.promos ? "- 이달의 시책/마감: " + stripPiiForAi(kb.promos) : "",
    kb.underwriting ? "- 인수완화/가입순서: " + stripPiiForAi(kb.underwriting) : "",
    kb.aiGuide ? "- 사업부 추가 지침: " + stripPiiForAi(kb.aiGuide) : "",
    kb.industryLimits ? "- 현행 업계한도 기준: " + stripPiiForAi(kb.industryLimits) : "",
    kb.fcpaCompliance ? "- 현행 금소법 필수 준수사항: " + stripPiiForAi(kb.fcpaCompliance) : "",
    kb.designStandards ? "- 설계/인수 판정 기준·방식: " + stripPiiForAi(kb.designStandards) : "",
    "",
    "",
    "[MODESTY 사내 업무 연락처·매니저 디렉토리 (업무용 공식 번호)]",
    rawDirectory || "- 지점 총무(오승령): 070-4607-3317 / 총괄이사(오중석): 010-4450-5048 / 대표(정해주): 010-5510-7736\n- 상세 원수사 32개사 매니저·지점장 연락처는 좌측 [설매 연락처 · 업계한도] 메뉴에서 바로 전화·문자·복사 가능합니다.",
    "",
    "[12월 원수사 인수지침·마감 핵심 요약]",
    rawUnderwriting || "- NH농협손보: 31010 간편 2027년 1월 +1배 예정 / 10년납 없음\n- 롯데손보: 일반·상해 1~8종 수술비 12월 판매중지 예정 / 월납 7일 70만\n- DB손보: 설계사 본인계약 불가 / 간병인 당타사 1증권 한도 / 수술비 6개월 내 업계 2건 한도\n- 메리츠화재: 5년 내 갑상선암 수술력 → 3·1 간편(정신형 진행) / 최소보험료 3만원 충족 필수\n- 라이나생명: 12월 시책 7·10년납만 적용(15년납 미적용) / 크라운 2년 내 연 3개\n- 삼성생명: 12/21~31 주력 건강보험 10만↑ 청약 시 50만원 추가 시상",
    "",
    "[현재 선택 고객 비식별 요약 (실명·연락처 제외)]",
    custSummary.age ? "- 보험나이/상령일: " + stripPiiForAi(custSummary.age) : "- 선택 고객 없음",
    custSummary.hira ? "- 병력/고지 요약: " + stripPiiForAi(custSummary.hira) : "",
    custSummary.premium ? "- 보험료 요약: " + stripPiiForAi(custSummary.premium) : "",
  ].filter(Boolean).join("\n");

  const payload = {
    system_instruction: { parts: [{ text: systemInstruction }] },
    contents: [
      {
        role: "user",
        parts: [{ text: contextBlock + "\n\n[질문]\n" + safeQuestion }],
      },
    ],
    generationConfig: { temperature: 0.2, maxOutputTokens: 900 },
  };

  const models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"];
  let lastErr = "";
  for (const model of models) {
    try {
      const res = await fetchWithTimeout(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        22000
      );
      const data = await res.json().catch(() => ({}));
      if (res.ok && data && data.candidates && data.candidates[0] && data.candidates[0].content) {
        const text = (data.candidates[0].content.parts || []).map((p) => p.text || "").join("\n").trim();
        return jsonResponse({ ok: true, mode: "gemini", model, answer: text }, 200);
      }
      lastErr = (data && data.error && data.error.message) || `HTTP ${res.status}`;
    } catch (e) {
      lastErr = e.message;
    }
  }
  const fbAns = buildLocalModestyAiAnswer(rawQuestion, rawDirectory, rawUnderwriting, kb, custSummary) || ('📌 **[MODESTY 로컬 실무 코파일럿 안내]**\n현재 외부 AI 서버 리전 제한으로 자체 실무 지식베이스로 응답합니다.\n\n' + (rawDirectory ? '• 원수사 매니저·연락처는 [원수사 설매 · 연락처] 메뉴 또는 "DB 매니저 번호", "삼성 매니저"처럼 질문하시면 즉시 조회됩니다.\n' : '') + (kb && kb.promos ? '\n[등록된 이달의 시책·소식지]\n' + String(kb.promos).slice(0, 450) : '• 시책·인수지침·업계한도는 각 전용 메뉴에서 실시간 수정 및 조회가 가능합니다.'));
    return jsonResponse({ ok: true, mode: 'local_fallback', answer: fbAns }, 200);
}

export default {
  async fetch(request, env, ctx) {
    _CURRENT_REQ_ORIGIN = request.headers.get("Origin") || "https://ai-insurance.co.kr";
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: getDynamicCorsHeaders() });
    }

    if (url.pathname === "/api/health") {
      const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
      const tilkoKey = env && env.TILKO_API_KEY ? String(env.TILKO_API_KEY).trim() : "";
      const geminiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY || env.GEMINI_KEY)
        ? String(env.GEMINI_API_KEY || env.GOOGLE_API_KEY || env.GEMINI_KEY).trim()
        : "";
      const isDeep = url.searchParams.get("deep") === "1";

      let gasProbe = { ok: false, latencyMs: 0, status: "미점검", detail: "실시간 테스트 버튼을 누르면 실제 응답을 검증합니다." };
      let tilkoProbe = { ok: false, latencyMs: 0, status: tilkoKey ? "키 등록됨(미검증)" : "키 미등록", detail: "" };
      let geminiProbe = { ok: false, fallbackReady: true, latencyMs: 0, status: geminiKey ? "키 등록됨(미검증)" : "키 미등록", detail: "" };

      if (isDeep) {
        const tasks = [];

        // 1) REAL Google Drive GAS Ping
        tasks.push((async () => {
          const t0 = Date.now();
          try {
            const gr = await fetchWithTimeout(`${gasUrl}?action=ping`, { method: "GET", redirect: "follow" }, 10000);
            const latencyMs = Date.now() - t0;
            const txt = await gr.text();
            let gj = null;
            try { gj = JSON.parse(txt); } catch (_e) { gj = null; }
            if (gr.ok && gj && (gj.ok || gj.status === "ok" || gj.version)) {
              gasProbe = {
                ok: true,
                latencyMs,
                status: "실제 통신 정상",
                version: gj.version || "GAS Live",
                detail: `구글 드라이브 웹앱 실제 응답 성공 (${latencyMs}ms · ${gj.message || gj.version || "정상"})`,
              };
            } else {
              gasProbe = {
                ok: false,
                latencyMs,
                status: `응답 오류 (${gr.status})`,
                detail: `GAS 서버가 JSON 정상 응답을 반환하지 않았습니다: ${txt.slice(0, 140)}`,
              };
            }
          } catch (e) {
            gasProbe = { ok: false, latencyMs: Date.now() - t0, status: "연결 실패", detail: e.message };
          }
        })());

        // 2) REAL Tilko RSA PublicKey Handshake Probe
        tasks.push((async () => {
          const t0 = Date.now();
          if (!tilkoKey || tilkoKey.length < 8) {
            tilkoProbe = { ok: false, latencyMs: 0, status: "TILKO_API_KEY 미등록", detail: "Cloudflare Variables에 TILKO_API_KEY가 없습니다." };
            return;
          }
          try {
            const pubKey = await getTilkoPublicKey(tilkoKey, true);
            const latencyMs = Date.now() - t0;
            tilkoProbe = {
              ok: Boolean(pubKey && pubKey.length > 40),
              latencyMs,
              status: "실제 인증서버 정상",
              detail: `Tilko RSA 공개키 실시간 핸드셰이크 성공 (${latencyMs}ms · 건보/심평원/Credit4u 활성)`,
            };
          } catch (e) {
            tilkoProbe = {
              ok: false,
              latencyMs: Date.now() - t0,
              status: "틸코 인증 실패",
              detail: `TILKO_API_KEY는 등록되어 있으나 실제 호출이 실패했습니다: ${e.message}`,
            };
          }
        })());

        // 3) REAL Gemini Live Generate Probe (detects region block / invalid key honestly!)
        tasks.push((async () => {
          const t0 = Date.now();
          if (!geminiKey) {
            geminiProbe = {
              ok: false,
              fallbackReady: true,
              latencyMs: 0,
              status: "키 미등록 (로컬엔진 동작)",
              detail: "GEMINI_API_KEY 미등록 — 자체 MODESTY 실무 DB·로컬 파서로 동작 중",
            };
            return;
          }
          try {
            const gr = await fetchWithTimeout(
              `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${encodeURIComponent(geminiKey)}`,
              {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  contents: [{ role: "user", parts: [{ text: "ping" }] }],
                  generationConfig: { maxOutputTokens: 5 },
                }),
              },
              8000
            );
            const latencyMs = Date.now() - t0;
            if (gr.ok) {
              geminiProbe = {
                ok: true,
                fallbackReady: true,
                latencyMs,
                status: "실제 AI 호출 정상",
                detail: `Gemini 2.5 Flash 실시간 응답 확인 (${latencyMs}ms)`,
              };
            } else {
              const errTxt = await gr.text();
              let reason = `HTTP ${gr.status}`;
              try {
                const ej = JSON.parse(errTxt);
                reason = (ej && ej.error && ej.error.message) || reason;
              } catch (_e2) { reason = errTxt.slice(0, 120); }
              const isRegion = /location is not supported/i.test(reason);
              geminiProbe = {
                ok: false,
                regionBlocked: isRegion,
                fallbackReady: true,
                latencyMs,
                status: isRegion ? "리전 제한 (자체엔진 자동대체)" : `AI 호출 오류 (${gr.status})`,
                detail: isRegion
                  ? `Cloudflare 엣지 리전 제한 감지됨 (${reason}) → MODESTY 자체 실무 AI·로컬 파서가 무중단 대체 동작 중`
                  : `실제 호출 실패 원인: ${reason}`,
              };
            }
          } catch (e) {
            geminiProbe = {
              ok: false,
              fallbackReady: true,
              latencyMs: Date.now() - t0,
              status: "네트워크 오류 (자체엔진 대체)",
              detail: e.message,
            };
          }
        })());

        await Promise.all(tasks);
      }

      return jsonResponse({
        ok: true,
        deepVerified: isDeep,
        checkedAt: new Date().toISOString(),
        version: WORKER_VERSION,
        tilkoConfigured: Boolean(tilkoKey.length >= 8),
        geminiConfigured: Boolean(geminiKey),
        gasConfigured: Boolean(gasUrl),
        gasPing: gasProbe,
        tilkoProbe,
        geminiProbe,
        routes: [
          "/api/health",
          "/api/drive/hub",
          "/api/gas",
          "/api/ai/chat",
          "/api/proposal/parse",
          "/api/existing/parse",
          "/api/tilko/auth",
          "/api/tilko/query",
          "/api/tilko/credit4u/contracts",
          "/api/tilko/credit4u/payouts",
          "/api/tilko/credit4u/sms-verify",
        ],
      });
    }

    if (url.pathname === "/api/drive/hub") {
      return handleDriveHubRoute(request, env);
    }

    if (url.pathname.startsWith("/api/tilko/")) {
      return handleTilkoRoute(request, env, url.pathname);
    }

    if (url.pathname.startsWith("/api/onetouch/")) {
      return handleOneTouchRoute(request, env, url.pathname);
    }

    if (url.pathname.startsWith("/api/customer/")) {
      return handleCustomerSyncRoute(request, env, url.pathname);
    }

    if (url.pathname.startsWith("/api/kb/")) {
      return handleKbRoute(request, env, url.pathname);
    }

    if (url.pathname.startsWith("/api/intel/")) {
      return handleMarketIntelRoute(request, env, url.pathname);
    }

    if (url.pathname.startsWith("/api/recruit/")) {
      return handleRecruitRoute(request, env, url.pathname);
    }

    if (url.pathname === "/api/ai/chat") {
      return handleAiChatRoute(request, env);
    }

    if (url.pathname === "/api/proposal/parse") {
      return handleProposalParseRoute(request, env);
    }

    if (url.pathname === "/api/existing/parse") {
      return handleExistingParseRoute(request, env);
    }

    if (url.pathname === "/api/gas") {
      return handleGasProxy(request, env, url);
    }

    if (url.pathname === "/api/dental/layout") {
      const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
      try {
        if (request.method === "GET") {
          const r = await fetchWithTimeout(
            gasUrl + "?action=getDentalLayout",
            { method: "GET", redirect: "follow" },
            15000
          );
          const j = await r.json().catch(() => ({ ok: false, message: "레이아웃 응답 파싱 실패" }));
          return jsonResponse(j, 200);
        }
        if (request.method === "POST") {
          const body = await request.json().catch(() => ({}));
          const r = await fetchWithTimeout(
            gasUrl,
            {
              method: "POST",
              headers: { "Content-Type": "text/plain;charset=utf-8" },
              body: JSON.stringify(Object.assign({}, body, { action: "saveDentalLayout" })),
              redirect: "follow",
            },
            15000
          );
          const j = await r.json().catch(() => ({ ok: false, message: "레이아웃 저장 응답 파싱 실패" }));
          return jsonResponse(j, 200);
        }
        return jsonResponse({ ok: false, message: "GET 또는 POST만 지원합니다." }, 405);
      } catch (err) {
        return jsonResponse({ ok: false, message: `레이아웃 API 오류: ${err.message}` }, 502);
      }
    }

    if (env && env.ASSETS && typeof env.ASSETS.fetch === "function") {
      let assetReq = request;
      let assetRes = await env.ASSETS.fetch(assetReq);
      if (assetRes.status === 404 && url.pathname.startsWith("/public/assets/")) {
        const strippedUrl = new URL(request.url);
        strippedUrl.pathname = url.pathname.replace("/public/assets/", "/");
        assetRes = await env.ASSETS.fetch(new Request(strippedUrl.toString(), request));
      } else if (assetRes.status === 404 && (url.pathname === "/modesty-engine.js" || url.pathname === "/widgets-2-7.js")) {
        const altUrl = new URL(request.url);
        altUrl.pathname = "/public/assets" + url.pathname;
        assetRes = await env.ASSETS.fetch(new Request(altUrl.toString(), request));
      }
      const headers = new Headers(assetRes.headers);
      headers.set("Access-Control-Allow-Origin", getDynamicCorsHeaders()["Access-Control-Allow-Origin"]);
      headers.set("X-Modesty-Version", WORKER_VERSION);
      if (url.pathname.endsWith(".js") || url.pathname.endsWith(".html") || url.pathname === "/") {
        headers.set("Cache-Control", "no-cache, no-store, must-revalidate");
      }
      return new Response(assetRes.body, {
        status: assetRes.status,
        statusText: assetRes.statusText,
        headers,
      });
    }
    if (false) {
      const assetRes = await env.ASSETS.fetch(request);
      const headers = new Headers(assetRes.headers);
      headers.set("Access-Control-Allow-Origin", "*");
      headers.set("X-Modesty-Version", WORKER_VERSION);
      if (url.pathname.endsWith(".js")) {
        headers.set("Cache-Control", "public, max-age=30, must-revalidate");
      }
      return new Response(assetRes.body, {
        status: assetRes.status,
        statusText: assetRes.statusText,
        headers,
      });
    }

    return new Response(`MODESTY Worker ${WORKER_VERSION} Active (ASSETS binding not attached)`, {
      status: 200,
      headers: { "Content-Type": "text/plain; charset=utf-8", "X-Modesty-Version": WORKER_VERSION, ...CORS_HEADERS },
    });
  },
};

/* === MODESTY_V88_7_MARKET_INTEL_AUTO_LEARN_START === */
let __V887_INTEL_MEM_CACHE__ = null;

function _v887StripHtml(str) {
  return String(str || "")
    .replace(/<[^>]+>/g, " ")
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&#39;/g, "'")
    .replace(/\s+/g, " ")
    .trim();
}

function _v887CurrentYearMonth() {
  const now = new Date(Date.now() + 9 * 3600 * 1000);
  const y = now.getUTCFullYear();
  const m = now.getUTCMonth() + 1;
  return `${y}년 ${m}월`;
}

function _v887ParseRssItems(xmlText, limit = 8) {
  const items = [];
  const itemRe = /<item>([\s\S]*?)<\/item>/gi;
  let m;
  while ((m = itemRe.exec(String(xmlText || ""))) && items.length < limit) {
    const blk = m[1];
    const title = _v887StripHtml((blk.match(/<title>([\s\S]*?)<\/title>/i) || [])[1] || "");
    const link = _v887StripHtml((blk.match(/<link>([\s\S]*?)<\/link>/i) || [])[1] || "");
    const pubDate = _v887StripHtml((blk.match(/<pubDate>([\s\S]*?)<\/pubDate>/i) || [])[1] || "");
    const desc = _v887StripHtml((blk.match(/<description>([\s\S]*?)<\/description>/i) || [])[1] || "");
    if (title) items.push({ title, link, pubDate, description: desc.slice(0, 260) });
  }
  return items;
}

async function _v887FetchNaverBlogSearch(query, env, display = 8) {
  const cid = env && env.NAVER_CLIENT_ID;
  const csec = env && env.NAVER_CLIENT_SECRET;
  if (cid && csec) {
    try {
      const url = `https://openapi.naver.com/v1/search/blog.json?query=${encodeURIComponent(query)}&display=${display}&sort=date`;
      const res = await fetchWithTimeout(
        url,
        {
          method: "GET",
          headers: {
            "X-Naver-Client-Id": cid,
            "X-Naver-Client-Secret": csec,
          },
        },
        10000
      );
      if (res.ok) {
        const j = await res.json().catch(() => ({}));
        if (Array.isArray(j.items)) {
          return j.items.map((it) => ({
            title: _v887StripHtml(it.title),
            link: it.link || "",
            source: _v887StripHtml(it.bloggername || "네이버 블로그"),
            pubDate: it.postdate || "",
            description: _v887StripHtml(it.description || ""),
            via: "naver_openapi",
          }));
        }
      }
    } catch (_e) {}
  }

  try {
    const rssUrl = `https://news.google.com/rss/search?q=${encodeURIComponent(query)}&hl=ko&gl=KR&ceid=KR:ko`;
    const r = await fetchWithTimeout(rssUrl, { method: "GET" }, 10000);
    if (r.ok) {
      const xml = await r.text();
      return _v887ParseRssItems(xml, display).map((it) => ({
        ...it,
        source: "웹·블로그 검색",
        via: "public_rss",
      }));
    }
  } catch (_e) {}
  return [];
}

async function _v887CallGeminiStructuredIntel(apiKey, promptText, useSearchGrounding = true) {
  if (!apiKey) return null;
  const models = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"];
  for (const model of models) {
    const payloads = useSearchGrounding
      ? [
          {
            contents: [{ role: "user", parts: [{ text: promptText }] }],
            tools: [{ google_search: {} }],
            generationConfig: { temperature: 0.25, maxOutputTokens: 2048 },
          },
          {
            contents: [{ role: "user", parts: [{ text: promptText }] }],
            generationConfig: { temperature: 0.25, maxOutputTokens: 2048 },
          },
        ]
      : [
          {
            contents: [{ role: "user", parts: [{ text: promptText }] }],
            generationConfig: { temperature: 0.25, maxOutputTokens: 2048 },
          },
        ];

    for (const payload of payloads) {
      try {
        const res = await fetchWithTimeout(
          `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          },
          22000
        );
        if (!res.ok) continue;
        const j = await res.json().catch(() => null);
        const cand = j && j.candidates && j.candidates[0];
        const parts = cand && cand.content && cand.content.parts;
        const rawText = Array.isArray(parts)
          ? parts.map((p) => p.text || "").join("\n").trim()
          : "";
        if (!rawText) continue;

        const groundingChunks =
          (cand &&
            cand.groundingMetadata &&
            cand.groundingMetadata.groundingChunks) ||
          [];
        const groundedUrls = groundingChunks
          .map((c) => (c.web ? { title: c.web.title || "", url: c.web.uri || "" } : null))
          .filter((x) => x && x.url);

        const jsonMatch = rawText.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
          try {
            const parsed = JSON.parse(jsonMatch[0]);
            parsed._groundedUrls = groundedUrls;
            parsed._model = model;
            return parsed;
          } catch (_pe) {}
        }
        return { rawSummary: rawText, _groundedUrls: groundedUrls, _model: model };
      } catch (_e) {}
    }
  }
  return null;
}

function _v887ExtractComplianceRegex(text) {
  const s = String(text || "");
  const patterns = [
    /(?:준법감시인|손해보험협회|생명보험협회|보험대리점협회|GA)[^\n]{0,18}심의필[^\n]{0,48}/g,
    /심의필\s*제?\s*[\d\-A-Za-z가-힣]+호[^\n]{0,30}/g,
    /유효기간\s*[:：]?\s*20\d{2}[.\-/년\s]+\d{1,2}[.\-/월\s]+\d{1,2}[^\n]{0,25}/g,
  ];
  const found = [];
  for (const re of patterns) {
    let m;
    while ((m = re.exec(s)) && found.length < 10) {
      const val = m[0].trim();
      if (val && !found.includes(val)) found.push(val);
    }
  }
  return found;
}

async function handleMarketIntelRoute(request, env, pathname) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;

  if (pathname === "/api/intel/latest" && request.method === "GET") {
    if (__V887_INTEL_MEM_CACHE__) {
      return jsonResponse({ ok: true, intel: __V887_INTEL_MEM_CACHE__, source: "memory" }, 200);
    }
    try {
      const r = await fetchWithTimeout(
        gasUrl + "?action=getSharedUiConfig",
        { method: "GET", redirect: "follow" },
        10000
      );
      const j = await r.json().catch(() => ({}));
      const saved = j && j.config && j.config.marketIntel ? j.config.marketIntel : null;
      if (saved) __V887_INTEL_MEM_CACHE__ = saved;
      return jsonResponse({ ok: true, intel: saved, source: saved ? "gas_v44" : "empty" }, 200);
    } catch (_e) {
      return jsonResponse({ ok: true, intel: __V887_INTEL_MEM_CACHE__, source: "fallback" }, 200);
    }
  }

  if (pathname === "/api/intel/auto-learn" && request.method === "POST") {
    const body = await request.json().catch(() => ({}));
    const targetMonth = String(body.targetMonth || _v887CurrentYearMonth()).trim();
    const keywords = String(
      body.keywords || "이달의 상품, 업계한도, 간편보험 3.10.5, 암주요치료비, 간병인일당"
    ).trim();

    const [blogHits, complianceHits] = await Promise.all([
      _v887FetchNaverBlogSearch(`site:blog.naver.com ${targetMonth} 보험 이달의 상품 ${keywords.split(",")[0] || ""}`, env, 8),
      _v887FetchNaverBlogSearch(`site:blog.naver.com ${targetMonth} 보험 준법감시인 심의필`, env, 8),
    ]);
    const instaHits = [];

    const apiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY);
    const seedContext = JSON.stringify({
      targetMonth,
      keywords,
      blogHits: blogHits.slice(0, 6),
      complianceHits: complianceHits.slice(0, 6),
      instaHits: instaHits.slice(0, 5),
    }).slice(0, 6000);

    const prompt = [
      `당신은 한국 GA 보험 전산(MODESTY)의 시장 인텔리전스 분석기입니다.`,
      `기준 시점: ${targetMonth} / 관심 키워드: ${keywords}`,
      `아래 수집된 검색 결과와 실시간 웹 검색(네이버 블로그 최근글, 타 조직·회사 심의필, 인스타그램 보험 게시물)을 바탕으로 JSON만 출력하세요.`,
      `[중요 금소법 원칙] 당사((주)더금융서비스) 금소법 기준은 별도 유지하므로, 타 조직·타사의 심의필 번호와 문구는 '비교·참고용'으로만 정리하고 절대 복붙 사용을 권하지 마세요.`,
      `수집 시드 데이터: ${seedContext}`,
      `반드시 아래 JSON 스키마로만 응답하세요:`,
      `{`,
      `  "targetMonth": "${targetMonth}",`,
      `  "blogProducts": [`,
      `    { "title": "상품/담보 트렌드 제목", "source": "출처(네이버 블로그/조직명)", "date": "날짜", "summary": "핵심 상품·한도·언더라이팅 포인트 1~2문장", "url": "URL" }`,
      `  ],`,
      `  "externalCompliance": [`,
      `    { "orgName": "타 조직/GA/원수사명", "reviewNo": "심의필 번호 패턴(확인된 경우)", "validUntil": "유효기간(확인된 경우)", "keyPhrase": "필수 고지·심의 문구 특징", "caution": "당사 금소법 기준과 대조 필요(복붙 금지)", "url": "URL" }`,
      `  ],`,
      `  "instagramTrends": [`,
      `    { "topic": "인스타 보험 카드뉴스·릴스 주제", "hook": "고객 시선을 끄는 핵심 카피/질문", "learningPoint": "상담·콘텐츠 적용 포인트", "url": "URL" }`,
      `  ],`,
      `  "monthlyActionBullets": [`,
      `    "이달의 자료(2-C)에 바로 반영할 핵심 요약 1줄 (최대 5개)"`,
      `  ]`,
      `}`,
    ].join("\n");

    const aiParsed = await _v887CallGeminiStructuredIntel(apiKey, prompt, true);

    const intel = {
      updatedAt: new Date().toISOString(),
      targetMonth,
      keywords,
      ourFcpaProtected: true,
      blogProducts:
        (aiParsed && Array.isArray(aiParsed.blogProducts) && aiParsed.blogProducts.length > 0)
          ? aiParsed.blogProducts
          : blogHits.map((b) => ({
              title: b.title,
              source: b.source || "네이버 블로그",
              date: b.pubDate || targetMonth,
              summary: b.description || "최근 네이버 블로그 보험 상품 글",
              url: b.link || "",
            })),
      externalCompliance:
        (aiParsed && Array.isArray(aiParsed.externalCompliance) && aiParsed.externalCompliance.length > 0)
          ? aiParsed.externalCompliance
          : complianceHits.map((c) => {
              const rx = _v887ExtractComplianceRegex(c.title + " " + c.description);
              return {
                orgName: c.source || "네이버 블로그 타조직",
                reviewNo: rx[0] || "본문 내 심의필 표기 확인 필요",
                validUntil: rx.find((x) => x.indexOf("유효기간") !== -1) || "",
                keyPhrase: c.description || c.title,
                caution: "참고용 — 당사 (주)더금융서비스 금소법 기준 별도 유지 (복붙 금지)",
                url: c.link || "",
              };
            }),
      instagramTrends:
        (aiParsed && Array.isArray(aiParsed.instagramTrends) && aiParsed.instagramTrends.length > 0)
          ? aiParsed.instagramTrends
          : instaHits.map((ig) => ({
              topic: ig.title || "인스타 보험 게시물",
              hook: ig.description || "공개 보험 카드뉴스·릴스 참고",
              learningPoint: "직접 인스타 게시물 캡션/URL을 아래 입력창에 붙여넣으면 정밀 학습됩니다.",
              url: ig.link || "",
            })),
      monthlyActionBullets:
        (aiParsed && Array.isArray(aiParsed.monthlyActionBullets) && aiParsed.monthlyActionBullets.length > 0)
          ? aiParsed.monthlyActionBullets
          : [
              `[${targetMonth} 블로그·시장 수집] 네이버 블로그 최근글 ${blogHits.length}건 · 타조직 심의필 ${complianceHits.length}건 · 인스타 ${instaHits.length}건 스캔 완료`,
            ],
      groundedUrls: (aiParsed && aiParsed._groundedUrls) || [],
      hasNaverApiKey: Boolean(env && env.NAVER_CLIENT_ID && env.NAVER_CLIENT_SECRET),
      hasGeminiKey: Boolean(apiKey),
    };

    __V887_INTEL_MEM_CACHE__ = intel;
    return jsonResponse({ ok: true, intel }, 200);
  }

  if (pathname === "/api/intel/ingest-social" && request.method === "POST") {
    const body = await request.json().catch(() => ({}));
    const sourceType = String(body.sourceType || "instagram").trim();
    const url = String(body.url || "").trim();
    const rawText = String(body.rawText || "").trim();
    const targetMonth = String(body.targetMonth || _v887CurrentYearMonth()).trim();

    if (!rawText && !url) {
      return jsonResponse({ ok: false, message: "인스타/블로그 URL 또는 본문 텍스트를 입력해 주세요." }, 400);
    }

    const complianceMatches = _v887ExtractComplianceRegex(rawText);
    const apiKey = env && (env.GEMINI_API_KEY || env.GOOGLE_API_KEY);
    let learnedItem = null;

    if (apiKey) {
      const ingestPrompt = [
        `다음은 설계사가 입력한 [${sourceType}] 보험 관련 게시물 자료입니다. (${targetMonth})`,
        url ? `URL: ${url}` : "",
        `본문:\n${rawText.slice(0, 4000)}`,
        `핵심 상품·한도·상담 포인트와 타사 심의필 문구(있는 경우)를 JSON으로 추출하세요.`,
        `{ "topic": "핵심 주제 1줄", "productPoints": ["상품/한도 포인트"], "complianceFound": "심의필 번호/문구(없으면 빈 문자열)", "copyHook": "고객 상담·카드뉴스 활용 문구 1줄", "actionBullet": "이달의 자료 반영용 1줄 요약" }`,
      ].join("\n");
      learnedItem = await _v887CallGeminiStructuredIntel(apiKey, ingestPrompt, false);
    }

    const item = {
      id: "social_" + Date.now(),
      learnedAt: new Date().toISOString(),
      sourceType,
      url,
      topic: (learnedItem && learnedItem.topic) || rawText.split(/\r?\n/)[0].slice(0, 60) || "외부 보험 게시물 학습",
      productPoints: (learnedItem && Array.isArray(learnedItem.productPoints) && learnedItem.productPoints) || [rawText.slice(0, 180)],
      complianceFound: (learnedItem && learnedItem.complianceFound) || complianceMatches.join(" / "),
      copyHook: (learnedItem && learnedItem.copyHook) || "",
      actionBullet:
        (learnedItem && learnedItem.actionBullet) ||
        `[${sourceType === "instagram" ? "인스타" : sourceType === "compliance" ? "타조직심의필" : "블로그"} 학습] ${(rawText.split(/\r?\n/)[0] || url).slice(0, 90)}`,
    };

    return jsonResponse({ ok: true, item }, 200);
  }

  return jsonResponse({ ok: false, message: "지원하지 않는 /api/intel 경로입니다." }, 404);
}
/* === MODESTY_V88_7_MARKET_INTEL_AUTO_LEARN_END === */



/* ============================================================================
 * MODESTY V89.0 — SIMPLE RECRUITMENT APPLY -> GOOGLE DRIVE DB (GAS)
 * Saves applicant (신입/경력/투잡 · 이름 · 전화번호) directly into Drive folder
 * "_MODESTY_같이하기_지원서DB" so 정해주 & 오중석 총괄이사 can review & call back.
 * ============================================================================ */
async function handleRecruitRoute(request, env, pathname) {
  const gasUrl = (env && env.MODESTY_GAS_URL) || DEFAULT_GAS_V44_URL;
  try {
    if (pathname === "/api/recruit/apply" && request.method === "POST") {
      const body = await request.json().catch(() => ({}));
      const allowedCats = ["신입", "경력", "투잡"];
      const category = allowedCats.includes(String(body.category || "").trim())
        ? String(body.category).trim()
        : "신입";
      const name = String(body.name || "").trim().slice(0, 40);
      const phone = String(body.phone || "").trim().slice(0, 30);

      if (!name || phone.replace(/[^0-9]/g, "").length < 9) {
        return jsonResponse({ ok: false, error: "이름과 올바른 전화번호를 입력해 주세요." }, 400);
      }

      const kstNow = new Date(Date.now() + 9 * 60 * 60 * 1000);
      const pad = (n) => String(n).padStart(2, "0");
      const kstStamp =
        `${kstNow.getUTCFullYear()}${pad(kstNow.getUTCMonth() + 1)}${pad(kstNow.getUTCDate())}_` +
        `${pad(kstNow.getUTCHours())}${pad(kstNow.getUTCMinutes())}${pad(kstNow.getUTCSeconds())}`;
      const kstReadable =
        `${kstNow.getUTCFullYear()}-${pad(kstNow.getUTCMonth() + 1)}-${pad(kstNow.getUTCDate())} ` +
        `${pad(kstNow.getUTCHours())}:${pad(kstNow.getUTCMinutes())}:${pad(kstNow.getUTCSeconds())} KST`;

      const safeName = name.replace(/[\\/:*?"<>|\s]+/g, "_");
      const safePhone = phone.replace(/[^0-9-]/g, "");
      const folderName = "_MODESTY_같이하기_지원서DB";

      const txtBody = [
        "========================================",
        "  MODESTY 같이하기 간편 지원서 접수",
        "========================================",
        `접수일시 : ${kstReadable}`,
        `지원구분 : ${category}`,
        `성    명 : ${name}`,
        `연 락 처 : ${phone}`,
        `유입경로 : ${String(body.source || "ai-insurance.co.kr")}`,
        `담당확인 : 정해주 / 오중석 총괄이사 연락 예정`,
        "========================================",
      ].join("\n");

      const jsonBody = JSON.stringify({
        version: "V89.0",
        submittedAtKST: kstReadable,
        submittedAtISO: new Date().toISOString(),
        category,
        name,
        phone,
        consent: true,
        source: String(body.source || "ai-insurance.co.kr"),
        status: "신규접수",
      }, null, 2);

      const txtFileName = `지원서_${kstStamp}_${category}_${safeName}_${safePhone}.txt`;
      const jsonFileName = `지원서_${kstStamp}_${category}_${safeName}.json`;

      const toB64 = (str) => btoa(unescape(encodeURIComponent(str)));

      const [txtRes, jsonRes] = await Promise.all([
        fetchWithTimeout(
          gasUrl,
          {
            method: "POST",
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: JSON.stringify({
              action: "uploadFile",
              customerName: folderName,
              fileName: txtFileName,
              mimeType: "text/plain",
              fileData: toB64(txtBody),
            }),
            redirect: "follow",
          },
          20000
        ).catch(() => null),
        fetchWithTimeout(
          gasUrl,
          {
            method: "POST",
            headers: { "Content-Type": "text/plain;charset=utf-8" },
            body: JSON.stringify({
              action: "uploadFile",
              customerName: folderName,
              fileName: jsonFileName,
              mimeType: "application/json",
              fileData: toB64(jsonBody),
            }),
            redirect: "follow",
          },
          20000
        ).catch(() => null),
      ]);

      const txtOk = !!(txtRes && txtRes.ok);
      const jsonOk = !!(jsonRes && jsonRes.ok);
      return jsonResponse({
        ok: txtOk || jsonOk,
        folderName,
        txtFileName,
        jsonFileName,
        submittedAtKST: kstReadable,
        message: "지원이 정상 접수되었습니다. 확인 후 오중석 총괄이사 또는 담당자가 연락드리겠습니다.",
      }, (txtOk || jsonOk) ? 200 : 502);
    }

    if (pathname === "/api/recruit/list" && request.method === "GET") {
      const gasRes = await fetchWithTimeout(
        gasUrl,
        {
          method: "POST",
          headers: { "Content-Type": "text/plain;charset=utf-8" },
          body: JSON.stringify({ action: "listCustomerFiles", customerName: "_MODESTY_같이하기_지원서DB" }),
          redirect: "follow",
        },
        15000
      ).catch(() => null);
      const gasJson = gasRes ? await gasRes.json().catch(() => ({ ok: false, files: [] })) : { ok: false, files: [] };
      const rawFiles = Array.isArray(gasJson.files) ? gasJson.files : [];
      const applicants = [];
      for (const f of rawFiles) {
        const fn = String((f && (f.origName || f.fileName || f.name)) || "");
        if (!fn.endsWith(".txt")) continue;
        // Pattern: 지원서_20261220_213000_투잡_홍길동_010-1234-5678.txt (may have GAS prefix like [09_청약·기타]_)
        const m = fn.match(/지원서_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})_(신입|경력|투잡)_(.+?)_([0-9-]{9,})\.txt$/);
        if (m) {
          applicants.push({
            id: f.fileId || fn,
            submittedAt: `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}`,
            category: m[7],
            name: m[8].replace(/_/g, " "),
            phone: m[9],
            url: f.url || "",
            fileName: fn,
          });
        } else {
          applicants.push({
            id: f.fileId || fn,
            submittedAt: f.savedAt || "",
            category: "지원",
            name: fn.replace(/\.txt$/i, ""),
            phone: "",
            url: f.url || "",
            fileName: fn,
          });
        }
      }
      applicants.sort((a, b) => String(b.submittedAt).localeCompare(String(a.submittedAt)));
      return jsonResponse({ ok: true, folderName: "_MODESTY_같이하기_지원서DB", count: applicants.length, applicants, drive: gasJson }, 200);
    }

    return jsonResponse({ ok: false, error: "Not Found" }, 404);
  } catch (err) {
    return jsonResponse({ ok: false, error: String((err && err.message) || err) }, 500);
  }
}

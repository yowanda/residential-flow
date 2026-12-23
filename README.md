<div align="center">

# 🌐 URnetwork Residential Flow

### From zero to a live residential exit IP

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=18&duration=2800&pause=900&color=2F81F7&center=true&vCenter=true&width=620&lines=Free+plan+%C2%B7+30+GiB%2Fday+%C2%B7+no+card;Tier-3+small+cities+hide+the+residential+exits;One+account+%3D+one+active+exit" alt="Typing SVG" />

<br/>

![Free Plan](https://img.shields.io/badge/Free_Plan-30_GiB%2Fday-2ea44f?style=for-the-badge)
![Residential](https://img.shields.io/badge/Exit-Residential-2f81f7?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

<br/>

A practical flow to get a residential exit on the Free plan.

</div>

---

## 🗺️ The flow at a glance

```mermaid
flowchart LR
    A["👤 Create account"] --> B["🔑 API key"]
    B --> C["🔎 Enumerate providers"]
    C --> D["🎯 Hunt tier-3"]
    D -->|"datacenter / seat fail"| D
    D -->|"hosting=False ✅"| E["🏠 Residential exit"]
    E --> F["📄 Clash config"]
```

---

## 1️⃣ Create the URnetwork account

1. Open [ur.io/app](https://ur.io/app) → **Sign in or create an account**
2. Sign in with any method URnetwork offers (Google, Apple, Microsoft, X, or email/password) — your choice. Complete whatever verification that provider asks for.
3. A new account has no network yet → enter a **network name**, accept the terms, turn off product updates.
4. Skip the Pro trial offer. The **Free Plan** is active: `30.00 GiB available, 0 used`.

> [!NOTE]
> The 14-day trial you may see is for the **yearly Pro plan by card**.
> The Free plan itself is **not a trial** — 30 GiB refreshes every day at 00:00 UTC.

---

## 2️⃣ Create an API key

1. **Account → API keys** — [ur.io/app/account/api-keys](https://ur.io/app/account/api-keys)
2. **Create API key**, fill in a Description.
3. The *"Your new API key"* dialog shows **only once**. Hit **Copy key** in full (starts with `urn_`, 56 characters) before pressing Done.
4. Store the key only in a Secure Vault / secret store. Never in chat, never in the repo.

<details>
<summary>🔍 <b>Verify the key is alive</b> (a bad copy returns 401)</summary>

<br/>

```bash
curl -s https://api.bringyour.com/account/api-keys \
  -H "Authorization: Bearer $URNETWORK_API_KEY"

# ✅ valid -> {"api_keys":[{"name":"...","create_time":"..."}]}
# ❌ wrong -> 401 Unauthorized
```

</details>

---

## 3️⃣ Enumerate providers

```bash
python3 scripts/residential.py enum
```

- `POST /network/find-provider-locations` — cities in the target country
- `POST /network/find-providers2` — per city, 2 rounds, excluding already-seen providers
- Expect a large candidate list for big countries

> [!TIP]
> Country-agnostic: pass other city names for other countries.
> The hunt / verify / config steps don't care which country you picked.
> Small countries may have only a handful of providers.

---

## 4️⃣ Hunt: take 1 residential exit

> [!WARNING]
> **Do not screen every candidate.** Screening every candidate burns quota and
> approvals. Try tier-3 small-city candidates in order, stop at the first residential hit.

```bash
python3 scripts/residential.py hunt
```

Per candidate:

| Step | Action |
|---|---|
| 1 | `POST /network/auth-client` with the provider `client_id` — failure = seat taken, move on |
| 2 | Egress test through the proxy → read the exit IP |
| 3 | Check the IP on ip-api — accept only when **`hosting=False`** |
| 4 | Reject → `POST /network/remove-client`, next candidate |
| 5 | Accept → save `winner.json`, **do not remove** — this is your 1 active exit |


---

## 5️⃣ Verify stability + write config

```bash
python3 scripts/residential.py verify   # 3x egress, same IP required
python3 scripts/residential.py config   # writes out/urnetwork-us-residential.yaml
```

<details>
<summary>📄 <b>FlClash / Clash config shape</b></summary>

<br/>

```yaml
proxies:
  - name: URnetwork-US-Residential
    type: http
    server: <proxy_host>
    port: <https_proxy_port>
    username: "<auth_token>"
    password: ""
    tls: true
proxy-groups:
  - name: PROXY
    type: select
    proxies: [URnetwork-US-Residential, DIRECT]
rules:
  - MATCH,PROXY
```

</details>

---

## 📊 Quota & seat facts

<div align="center">

| Fact | Detail |
|---|---|
| 🆓 Free quota | **30 GiB/day**, resets 00:00 UTC, no rollover |
| 1️⃣ Exits | **1 account = 1 active exit** — N exits need N accounts |
| 🪑 Seats | Contested. `auth-client` failure is normal, try the next candidate |
| 💀 Lifetime | An exit can die anytime (provider offline) — re-run `hunt` to replace it |

</div>

---

## 🔐 Security

> [!CAUTION]
> The API key is **full network access**. Vault only.
> On leak: create a new key → deploy → delete the old key under Account → API keys.

- `winner.json` and the generated config contain the `auth_token` — **never commit** (`.gitignore` covers them).
- Inside Muse, every new proxy host triggers an egress approval card; "always allow" covers only that host. That is exactly why `hunt` stops at the first residential exit instead of mass-screening.

---

## 🔗 References

- 📚 API docs — [ur.io/docs/api](https://ur.io/docs/api)
- 🆓 Free plan — [ur.io/docs/free-vpn](https://ur.io/docs/free-vpn)

<div align="center">

<br/>

<img src="https://capsule-render.vercel.app/api?type=waving&color=2f81f7&height=90&section=footer" alt="footer" />

⭐ if it saved you the datacenter detour.

</div>

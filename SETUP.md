# Profile README Setup & Maintenance Guide

Everything is wired up and ready to go once merged into `main`. Here is the quick post-merge checklist to bring all automated widgets live and personalize your links.

## 1. Enable Workflow Write Permissions (One-Time Check)
1. Go to **Settings → Actions → General** in `Bhumgara/Bhumgara`.
2. Under **Workflow permissions**, ensure **Read and write permissions** is selected (each workflow also declares `permissions: contents: write` explicitly).

## 2. Trigger Your First Runs Immediately (Optional)
All scheduled workflows run daily on staggered UTC schedules so they never collide on pushes. Right after merging, you can populate live SVGs right away under the **Actions** tab via **Run workflow**:

| Workflow | File | What It Generates | Secret Needed? |
| :--- | :--- | :--- | :--- |
| **GitHub Profile 3D Contrib** | `.github/workflows/profile-3d.yml` | `profile-3d-contrib/profile-night-green.svg` & `profile-green-animate.svg` | None (`GITHUB_TOKEN`) |
| **Generate Contribution Snake** | `.github/workflows/snake.yml` | `assets/snake-dark.svg` & `assets/snake-light.svg` | None (`GITHUB_TOKEN`) |
| **Generate Contribution Pac-Man** | `.github/workflows/pacman.yml` | `assets/pacman-dark.svg` & `assets/pacman-light.svg` | None (`GITHUB_TOKEN`) |
| **GitHub Metrics Infographic** | `.github/workflows/metrics.yml` | `assets/github-metrics.svg` | Optional `METRICS_TOKEN` PAT for private stats |
| **WakaTime Readme Stats** | `.github/workflows/waka-readme.yml` | Updates `<!--START_SECTION:waka-->` in `README.md` | `WAKATIME_API_KEY` (gracefully skips until set) |

## 3. Optional Secrets
Add these under **Settings → Secrets and variables → Actions** whenever you're ready:

- **`WAKATIME_API_KEY`** *(for `anmol098/waka-readme-stats`)*: Create a free account at [wakatime.com](https://wakatime.com/), install the VS Code / editor extension, and copy your API key into this secret. *(Optionally also add a `GH_TOKEN` PAT if you want private-repo commit counts in WakaTime stats.)*
- **`METRICS_TOKEN`** *(optional upgrade for `lowlighter/metrics`)*: Works out of the box using `GITHUB_TOKEN`, or add a classic Personal Access Token (`read:user`, `repo` if including private stats) for richer metrics.

## 4. Personalize Social Badges & Custom Badges
- Open `README.md` and uncomment the **LinkedIn / Portfolio / Email** `TODO` block near the top to add your contact links.
- Want more custom Shields.io badges? Use [MichaelCurrin/badge-generator](https://michaelcurrin.github.io/badge-generator/) and match `color=2ea043&labelColor=0d1117&style=for-the-badge` for the GitHub Emerald palette.

## 5. Reserved for Later: Blog Post Workflow (`gautamkrishnar/blog-post-workflow`)
When you start publishing posts (Dev.to, Medium, Substack, personal blog, or YouTube):
1. Rename `.github/workflows/blog-post-workflow.yml.disabled` → `.github/workflows/blog-post-workflow.yml`.
2. Replace `feed_list` with your real RSS/Atom feed URLs.
3. Uncomment the **Latest Writing** section in `README.md` (with `<!-- BLOG-POST-LIST:START -->` and `<!-- BLOG-POST-LIST:END -->`).

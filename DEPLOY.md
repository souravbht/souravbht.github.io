# Deploying to GitHub Pages

## Step 1 — Create the repository

1. Go to [github.com/new](https://github.com/new)
2. Name it exactly: `<your-username>.github.io`  
   *(e.g. `bsourav.github.io`)*
3. Set it to **Public**
4. Click **Create repository**

## Step 2 — Push your files

```bash
# In the folder containing index.html
git init
git add index.html
git commit -m "Initial personal site"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-username>.github.io.git
git push -u origin main
```

## Step 3 — Enable GitHub Pages

1. Go to your repo → **Settings** → **Pages**
2. Under *Source*, select **Deploy from a branch**
3. Choose branch: `main`, folder: `/ (root)`
4. Click **Save**

Your site will be live at **https://\<your-username\>.github.io** within 1–2 minutes.

---

## Customising the template

| What to change | Where in index.html |
|---|---|
| Your name & title | `hero-name`, `hero-title` |
| Bio paragraph | `hero-bio` |
| Photo | Replace `hero-avatar-placeholder` emoji with `<img src="photo.jpg">` |
| Social links | `hero-social` section — update `href` values |
| Skills | `skills-grid` — edit or add `skill-card` blocks |
| Work experience | `timeline` section |
| Projects | `projects-grid` — edit `project-card` blocks |
| Contact email | `contact-detail` section |
| CV download | Set `href="resume.pdf"` and add your PDF |

## Connecting the contact form (Formspree)

1. Sign up at [formspree.io](https://formspree.io) (free tier available)
2. Create a new form — copy the endpoint URL
3. In `index.html`, find `const FORM_ENDPOINT = '';`
4. Paste your endpoint: `const FORM_ENDPOINT = 'https://formspree.io/f/XXXXXXXX';`
5. Commit and push — the form will now send emails to `bsourav@gmail.com`

## Adding a custom domain (optional)

1. Buy a domain (Namecheap, Cloudflare, etc.)
2. In your repo → **Settings → Pages → Custom domain** — enter your domain
3. At your DNS provider, add a CNAME record: `www` → `<your-username>.github.io`
4. Check **Enforce HTTPS** once DNS propagates

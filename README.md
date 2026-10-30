# Capstone PHM frontend

A beginner-friendly React + TypeScript starter, powered by Vite. It includes a responsive page and a small counter so you can see how components, typed inputs, and interactive state work together.

This is a frontend only. It does not connect to a database, calendar, Gmail, or any backend yet. No API keys or environment variables are needed to run it.

## 1. Install the tools

- Install **Node.js 24 LTS** from [nodejs.org](https://nodejs.org/). Node runs the development tools; its installer also includes **npm**, which downloads the project's dependencies.
- Install an editor such as [Visual Studio Code](https://code.visualstudio.com/).
- If you need to clone this repository, install [Git](https://git-scm.com/). You can also download and extract the repository ZIP from GitHub.

After installing Node, open a new terminal and run these commands one at a time:

```sh
node --version
npm --version
```

Both should print a version number. The Node version should start with `v24.`. If you already use nvm, run `nvm install` followed by `nvm use` inside this folder; `.nvmrc` selects Node 24.

## 2. Open the project

If you already have this folder on your computer, open it in VS Code using **File → Open Folder**. Then choose **Terminal → New Terminal**.

If you need to clone it first, copy the repository's clone URL from GitHub's **Code** button, then run:

```sh
git clone YOUR_REPOSITORY_URL
cd Capstone-PHM
```

Replace `YOUR_REPOSITORY_URL` with the URL you copied. If the downloaded folder has a different name, use that name in the `cd` command. If the frontend lives on a separate branch, switch to the branch your friend shared with you before continuing.

Your terminal should now be in the folder containing `package.json`. This file lists the tools the project needs and the commands you can run.

## 3. Install and start

Run:

```sh
npm install
npm run dev
```

The first command downloads dependencies into `node_modules`. The second starts a local development server. Open the **Local** URL printed in the terminal, usually [http://localhost:5173](http://localhost:5173).

Leave the terminal running while you work. Press **Ctrl+C** in that terminal to stop the server. To work again later, run `npm run dev`; you do not need to reinstall dependencies every time.

## 4. Make your first edit

1. Open `src/App.tsx` in your editor.
2. Find `Your frontend starts here.` and replace it with your own heading.
3. Save the file. The browser should update automatically.
4. Open `src/index.css` to change colors, spacing, or fonts.
5. Try the **Add one** and **Reset** buttons. Their code is in `src/components/Counter.tsx`.

React builds pages from **components**: functions that return markup. Files ending in `.tsx` combine TypeScript with JSX, the HTML-like markup React uses. **Props** are inputs passed into a component, and **state** is information that can change while the page is open. The counter demonstrates both. Its value resets when you reload the page because it is not saved anywhere.

To add a component, create a `.tsx` file in `src/components`, export a function from it, then import and use it in `App.tsx`, just like `<Counter initialCount={0} />`.

## Where things go

```text
src/
  components/
    Counter.tsx      Reusable example component
  App.tsx            Main page — start editing here
  index.css          Styles shared by the app
  main.tsx           Connects React to the HTML page
public/              Static files served as-is, such as images
index.html           HTML shell and browser-tab title
package.json         Dependencies and runnable commands
package-lock.json    Exact dependency versions — keep this in Git
vite.config.ts       Development server and build configuration
tsconfig*.json       TypeScript configuration with strict checks
.oxlintrc.json       Code-quality checking configuration
.nvmrc               Node version for nvm users
```

For example, place `photo.png` in `public/` and reference it as `<img src="/photo.png" alt="Describe the photo" />`.

## Useful commands

Run these from the folder containing `package.json`:

| Command | What it does |
| --- | --- |
| `npm install` | Installs dependencies; use again after dependency changes |
| `npm ci` | Installs exactly the locked versions for a reproducible setup |
| `npm run dev` | Starts the development server with automatic updates |
| `npm run typecheck` | Checks TypeScript types without producing a website build |
| `npm run lint` | Checks for common code mistakes with Oxlint |
| `npm run build` | Checks types and creates the production website in `dist/` |
| `npm run preview` | Serves the existing production build locally for inspection |

Before sharing changes, run `npm run lint` and `npm run build`. To inspect the production build, run `npm run build` followed by `npm run preview`, then open the URL it prints. Preview is a local check; deployment requires uploading `dist/` to a static website host.

## Troubleshooting

- **“node” or “npm” is not recognized:** install Node 24, then restart the terminal or VS Code.
- **Cannot find `package.json`:** your terminal is in the wrong folder. Open a terminal in the project root.
- **The page does not open:** check that `npm run dev` is still running and use the exact URL it prints. If port 5173 is busy, Vite may choose another port.
- **Missing package or module:** run `npm install` in the project root, then restart the server.
- **TypeScript error:** read the filename and line number in the terminal. TypeScript reports mismatched types and unused code; correct the indicated line and save.
- **PowerShell blocks `npm.ps1`:** try `npm.cmd install` and `npm.cmd run dev`, or use a Command Prompt terminal.

## Environment files and existing local folders

The previous tracked Python backend files were removed for this frontend setup. Existing untracked or ignored files and folders were preserved, including local Python environments, data, secrets, and `.env` files. They are not needed to run this frontend. The backend remains available on your other Git branch.

`node_modules/`, `dist/`, and local environment files are ignored by Git. Keep `package-lock.json` committed so other people get the same dependencies.

If you add frontend environment settings later, Vite exposes variables prefixed with `VITE_` to browser code through `import.meta.env`. Those values are public: never put passwords, private tokens, or database credentials in them. Keep sensitive backend operations on a server.

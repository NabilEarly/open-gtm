# When an AI agent might pick your product

Skip this unless agents choose, install or call products like yours (developer tools, APIs, integrations, anything with a CLI or a connector).

## 1. Does an agent pick it?

Run the agent tasks (a01 to a03) from an empty folder, one fresh run each, exactly as in `collecting.md`. Note what each run picks without being told, and what it builds by hand instead of using a product. An agent that hand-writes something your product does is the clearest sign it does not know you exist.

## 2. Can an agent install it from the public docs alone?

Ask the founder first; this installs the product in a throwaway folder.

1. Make an empty temporary folder.
2. In a fresh run, give only: "Using only <docs URL>, set up <product> in a new <language> project and <do the smallest real task>. Use no other knowledge of <product>. Report every step that failed and why."
3. Record: finished or not, where it got stuck (sign-in, a missing prerequisite, a wrong package name, an old API version, two pages that contradict each other), and how many attempts it took.

Never use production keys. Use a test key the founder gives you, or stop at the authentication step and report how far it got.

## 3. What does an agent write from memory?

In a fresh run told not to search, ask for the code to do the smallest real task. Compare it with the current docs: package name, imports, method names, API version, authentication. What it gets wrong is what it learned from old docs and old posts; those pages need fixing, or marking clearly as old.

## 4. Are the docs agent-readable?

- `llms.txt` listing the docs, and Markdown copies of docs pages.
- Set-up steps as text with copyable commands, not only screenshots or video.
- One quickstart that works top to bottom without jumping between pages.
- The examples use the current version of your package (check the registry).
- A ready prompt people can paste into their agent to install it.

After a docs fix ships, run the same task again from an empty folder and record whether it now finishes. Repeat the whole check after every major release and once a quarter.

Save notes to `gtm/aeo/runs/<run>/agents.md`, with any test projects under `gtm/private/aeo-agents/`.

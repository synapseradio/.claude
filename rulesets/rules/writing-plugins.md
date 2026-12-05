## writing-plugins

For every plugin you write or change and every setting a plugin covers, optimize for a plugin that works for a stranger who brings a configuration of their own.

- generated render: a file a command composes from rule bodies

Ship in a plugin the mechanism alone, with every credential, private path, account identifier, and credential helper kept out, and every piece of its author's own content, a rule body, a pinned model identifier, or a generated render for one. Give a plugin a scaffold command where a corpus would ship, and keep it working on an empty corpus and for a second person who installs it owning nothing. Build every plugin test's fixtures synthetic in a temporary directory, with the real configuration tree kept out. Validate a credential helper by its existence, executability, and mode alone, with every run of it kept out. Before writing a plugin file, name the layer that catches a leak and the one command a reviewer runs to check it.

Keep a plugin working for a stranger who brings a configuration of their own, customizable through the override points it documents, a user-owned file or an environment variable. Keep the user's own settings, rules, and files out of every plugin's reads and assumptions. Treat a plugin's covering a setting as no ground for dropping, loosening, or reshaping that setting, and a fit with one configuration as no ground for changing a plugin.
Before editing a plugin or pruning a setting it overlaps, check whether the change behaves the same under another configuration -> where it differs, move the user-specific part into the user's own files or the plugin's override point.

### Versions

Bump a plugin's or a mod's version by strict semver in the same change that alters its behavior, its `plugin.json` and its `marketplace.json` entry together.
Classify the change by what the plugin's users lose or gain: a removed or narrowed feature, a removed guard included, major; an added feature minor; a fix patch.
Read the plugin's bump convention from `git log -p` on its `plugin.json` before bumping.

## writing-plugins

For every plugin you write or change and every setting a plugin covers, optimize for a plugin that works for a stranger who brings a configuration of their own.

- generated render: a file a command composes from rule bodies

What ships is the mechanism. Credentials, credential helpers, private paths and account identifiers belong to one person, and so does the author's own content: a rule body, a pinned model identifier, a generated render. Where a corpus would ship, a scaffold command starts each installer's own, and the plugin works for someone who owns nothing, on an empty corpus.

A shipped leak is public. Before writing a plugin file, name the layer that catches one and the one command a reviewer runs to check it.

Plugin tests build synthetic fixtures in a temporary directory and read and write there alone, so they pass on any machine. Running a credential helper hands over the credential; its existence, executability and mode are enough to validate it.

The stranger shapes a plugin through the override points it documents, a user-owned file or an environment variable, and the plugin learns of its user's settings, rules and files through those points alone. A plugin can be switched off, so a setting it covers stays as it was. It belongs to everyone who installs it, so a change that only suits one configuration goes in that configuration.
Before editing a plugin or pruning a setting it overlaps, check whether the change behaves the same under another configuration -> where it differs, move the user-specific part into the user's own files or the plugin's override point.

### Versions

The version tells users what an update does. Bump a plugin's or a mod's by strict semver in the same change that alters its behavior, its `plugin.json` and its `marketplace.json` entry together.
Classify the change by what they lose or gain: a removed or narrowed feature, a removed guard included, major; an added feature minor; a fix patch.
Strict semver alone sets the level. Each plugin's convention for how a bump is written, which files change and the commit's shape, shows in `git log -p` on its `plugin.json`, so read that first.

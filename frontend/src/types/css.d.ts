// Global stylesheet side-effect imports (e.g. `import "./globals.css"`) have no type.
// Next bundles them fine; this declaration stops stricter editor TypeScript servers from
// flagging the import as an unresolved module.
declare module "*.css";

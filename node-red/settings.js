module.exports = {
  uiHost: "127.0.0.1",
  uiPort: 1881,
  httpAdminRoot: false,
  httpNodeRoot: false,
  flowFile: "/opt/linux-device-lab/node-red/flows.json",
  userDir: "/opt/linux-device-lab/state/node-red",
  credentialSecret: false,
  logging: { console: { level: "info", metrics: false, audit: false } },
  externalModules: {
    autoInstall: false,
    palette: { allowInstall: false, allowUpload: false },
    modules: { allowInstall: false },
  },
  functionExternalModules: false,
};

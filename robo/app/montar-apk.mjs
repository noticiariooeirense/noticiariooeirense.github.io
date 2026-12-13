// Monta o app Android do Noticiário Oeirense a partir do site (Trusted Web Activity, como o Google recomenda).
// Roda no GitHub Actions. Não usa Play Store: o arquivo .apk fica para download no site.
// Variáveis: KS (arquivo da chave), KSPASS (senha da chave), VERSAO (número da versão).
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { Config, JdkHelper, AndroidSdkTools, TwaGenerator, TwaManifest, GradleWrapper, ConsoleLog } from "@bubblewrap/core";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.resolve(AQUI, "..", "..");
const SITE = "https://noticiariooeirense.github.io/";
const PACOTE = "io.github.noticiariooeirense.app";
const ALIAS = "noticiario";
const log = new ConsoleLog("app");

const KS = path.resolve(process.env.KS || "");
const PASS = process.env.KSPASS || "";
const VERSAO = Math.max(1, parseInt(process.env.VERSAO || "1", 10));
if (!fs.existsSync(KS) || !PASS) throw new Error("faltou a chave de assinatura (KS/KSPASS)");

const wm = JSON.parse(fs.readFileSync(path.join(RAIZ, "manifest.webmanifest"), "utf8"));
const tm = TwaManifest.fromWebManifestJson(new URL(SITE + "manifest.webmanifest"), wm);
tm.packageId = PACOTE;
tm.name = "Noticiário Oeirense";
tm.launcherName = "Noticiário";
tm.appVersionCode = VERSAO;
tm.appVersionName = `1.0.${VERSAO}`;
tm.signingKey = { path: KS, alias: ALIAS };
tm.enableNotifications = true;
tm.fallbackType = "customtabs";
tm.generatorApp = "noticiario-oeirense";

const projeto = path.join(AQUI, "projeto");
const saida = path.join(AQUI, "saida");
fs.rmSync(projeto, { recursive: true, force: true });
fs.mkdirSync(projeto, { recursive: true });
fs.mkdirSync(saida, { recursive: true });

const config = new Config(process.env.JAVA_HOME, process.env.ANDROID_HOME || process.env.ANDROID_SDK_ROOT);
const jdk = new JdkHelper(process, config);
const sdk = await AndroidSdkTools.create(process, config, jdk, log);
if (!(await sdk.checkBuildTools())) await sdk.installBuildTools();

log.info("Gerando o projeto Android…");
await new TwaGenerator().createTwaProject(projeto, tm, log);
fs.writeFileSync(path.join(projeto, "twa-manifest.json"), JSON.stringify(tm.toJson(), null, 2));

log.info("Compilando…");
await new GradleWrapper(process, sdk, projeto).assembleRelease();
const semAssinar = path.join(projeto, "app", "build", "outputs", "apk", "release", "app-release-unsigned.apk");
const alinhado = path.join(projeto, "alinhado.apk");
const final = path.join(saida, "noticiario-oeirense.apk");
await sdk.zipalign(semAssinar, alinhado);
await sdk.apksigner(KS, PASS, ALIAS, PASS, alinhado, final);
const mb = (fs.statSync(final).size / 1048576).toFixed(1);
log.info(`Pronto: ${final} (${mb} MB, versão 1.0.${VERSAO})`);
fs.writeFileSync(path.join(saida, "info.json"), JSON.stringify({ versao: `1.0.${VERSAO}`, mb }));

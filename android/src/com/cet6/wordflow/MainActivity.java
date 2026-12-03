package com.cet6.wordflow;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class MainActivity extends Activity {
    private static final int REQ_FILE_IMPORT = 2001;
    private static final int REQ_FILE_EXPORT = 2002;
    private static final int REQ_NOTIF_PERM = 2003;
    private static final int REQ_INSTALL_UNKNOWN = 2004;

    private WebView webView;
    private AudioEngine fgAudio;
    private final ExecutorService speakExec = Executors.newSingleThreadExecutor();
    private final ExecutorService netExec = Executors.newSingleThreadExecutor();
    private final ExecutorService updateExec = Executors.newSingleThreadExecutor();
    private ValueCallback<Uri[]> fileUploadCallback = null;
    private String pendingExportJson = null;
    private boolean pendingInstallAfterPerm = false;
    private long lastBackPressMs = 0L;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        fgAudio = new AudioEngine(this);
        webView = new WebView(this);
        setContentView(webView);

        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(true);
        ws.setBuiltInZoomControls(false);
        ws.setDisplayZoomControls(false);
        ws.setTextZoom(100);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);

        webView.setOverScrollMode(WebView.OVER_SCROLL_NEVER);
        webView.addJavascriptInterface(new JSBridge(), "AndroidBridge");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (uri != null && AssetMime.VIRTUAL_HOST.equalsIgnoreCase(uri.getHost())) {
                    WebResourceResponse resp = AssetMime.openAssetResponse(MainActivity.this, uri.getPath());
                    if (resp != null) return resp;
                }
                return super.shouldInterceptRequest(view, request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (uri != null && AssetMime.VIRTUAL_HOST.equalsIgnoreCase(uri.getHost())) {
                    return false;
                }
                if (uri != null && ("http".equalsIgnoreCase(uri.getScheme()) || "https".equalsIgnoreCase(uri.getScheme()))) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, uri));
                        return true;
                    } catch (Exception ignored) {}
                }
                return false;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(
                    WebView view,
                    ValueCallback<Uri[]> filePathCallback,
                    FileChooserParams fileChooserParams) {
                if (fileUploadCallback != null) {
                    fileUploadCallback.onReceiveValue(null);
                }
                fileUploadCallback = filePathCallback;
                Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                try {
                    startActivityForResult(Intent.createChooser(intent, "选择学习进度 JSON 备份文件"), REQ_FILE_IMPORT);
                    return true;
                } catch (Exception e) {
                    fileUploadCallback = null;
                    return false;
                }
            }
        });

        EarGrindService.setStateListener(stateJson -> runOnUiThread(() -> {
            if (webView != null) {
                String js = "window.onAndroidEarGrindState && window.onAndroidEarGrindState(" + JSONObject.quote(stateJson) + ");";
                webView.evaluateJavascript(js, null);
            }
        }));

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF_PERM);
            }
        }

        webView.loadUrl("https://" + AssetMime.VIRTUAL_HOST + "/index.html");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_FILE_IMPORT) {
            Uri[] results = null;
            if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                results = new Uri[]{data.getData()};
            }
            if (fileUploadCallback != null) {
                fileUploadCallback.onReceiveValue(results);
                fileUploadCallback = null;
            }
        } else if (requestCode == REQ_FILE_EXPORT) {
            if (resultCode == RESULT_OK && data != null && data.getData() != null && pendingExportJson != null) {
                try (OutputStream os = getContentResolver().openOutputStream(data.getData())) {
                    if (os != null) {
                        os.write(pendingExportJson.getBytes(StandardCharsets.UTF_8));
                        Toast.makeText(this, "✓ 进度备份已导出保存", Toast.LENGTH_SHORT).show();
                    }
                } catch (Exception e) {
                    Toast.makeText(this, "导出失败：" + e.getMessage(), Toast.LENGTH_SHORT).show();
                }
            }
            pendingExportJson = null;
        } else if (requestCode == REQ_INSTALL_UNKNOWN) {
            boolean wasPending = pendingInstallAfterPerm;
            pendingInstallAfterPerm = false;
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O || getPackageManager().canRequestPackageInstalls()) {
                if (wasPending) launchApkInstaller();
            } else {
                emitUpdateProgress(-1, 0L, 0L, "尚未开启「允许安装未知来源应用」，请在系统设置开启后再点击一次安装");
            }
        }
    }

    private void emitUpdateProgress(int pct, long done, long total, String msg) {
        runOnUiThread(() -> {
            if (webView != null) {
                webView.evaluateJavascript(
                        "window.onAppUpdateProgress && window.onAppUpdateProgress("
                                + pct + "," + done + "," + total + "," + JSONObject.quote(msg != null ? msg : "") + ");",
                        null
                );
            }
        });
    }

    private void launchApkInstaller() {
        File apk = ApkFileProvider.getUpdateApkFile(this);
        if (!apk.isFile()) {
            emitUpdateProgress(-1, 0L, 0L, "安装包文件不存在，请重新点击下载");
            return;
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !getPackageManager().canRequestPackageInstalls()) {
            pendingInstallAfterPerm = true;
            emitUpdateProgress(100, apk.length(), apk.length(), "请在弹出的系统设置中开启「允许来自此来源的应用」，开启后返回即可安装");
            try {
                Intent permIntent = new Intent(
                        Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.parse("package:" + getPackageName())
                );
                startActivityForResult(permIntent, REQ_INSTALL_UNKNOWN);
            } catch (Exception e) {
                pendingInstallAfterPerm = false;
                emitUpdateProgress(-1, 0L, 0L, "无法打开安装权限设置：" + e.getMessage());
            }
            return;
        }
        try {
            Uri contentUri = Uri.parse("content://" + ApkFileProvider.AUTHORITY + "/update.apk");
            Intent installIntent = new Intent(Intent.ACTION_VIEW);
            installIntent.setDataAndType(contentUri, "application/vnd.android.package-archive");
            installIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(installIntent);
            emitUpdateProgress(100, apk.length(), apk.length(), "已调起系统安装界面，请点击「更新」完成升级（学习进度会完整保留）");
        } catch (Exception e) {
            emitUpdateProgress(-1, 0L, 0L, "调起系统安装器失败：" + e.getMessage());
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (webView != null) {
            webView.evaluateJavascript("window.__handleAndroidBack ? window.__handleAndroidBack() : false", value -> {
                if ("true".equals(value)) return;
                long now = System.currentTimeMillis();
                if (now - lastBackPressMs < 1800) {
                    finish();
                } else {
                    lastBackPressMs = now;
                    Toast.makeText(MainActivity.this, "再按一次返回退出六级备考台", Toast.LENGTH_SHORT).show();
                }
            });
            return;
        }
        super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        EarGrindService.setStateListener(null);
        speakExec.shutdownNow();
        netExec.shutdownNow();
        updateExec.shutdownNow();
        if (fgAudio != null) fgAudio.release();
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private void dispatchEarGrindIntent(String action, String queueJson, String cfgJson) {
        if (EarGrindService.ACTION_START.equals(action)) {
            // Avoid Android Binder 1MB TransactionTooLargeException when starting 2,158-word 10-unit queues!
            EarGrindService.setPendingStartPayload(queueJson, cfgJson);
        }
        Intent i = new Intent(this, EarGrindService.class);
        i.setAction(action);
        if (EarGrindService.ACTION_START.equals(action) || EarGrindService.ACTION_RESUME.equals(action)) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(i);
            } else {
                startService(i);
            }
        } else {
            startService(i);
        }
    }

    public class JSBridge {
        @JavascriptInterface
        public boolean isAndroidApp() {
            return true;
        }

        @JavascriptInterface
        public String loadProgress() {
            return ProgressStore.load(MainActivity.this);
        }

        @JavascriptInterface
        public boolean saveProgress(String json) {
            return ProgressStore.save(MainActivity.this, json);
        }

        @JavascriptInterface
        public void exportProgress(String json, String filename) {
            pendingExportJson = json;
            runOnUiThread(() -> {
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("application/json");
                intent.putExtra(Intent.EXTRA_TITLE, filename != null ? filename : "cet6-wordflow-backup.json");
                try {
                    startActivityForResult(intent, REQ_FILE_EXPORT);
                } catch (Exception e) {
                    Toast.makeText(MainActivity.this, "无法打开保存窗口：" + e.getMessage(), Toast.LENGTH_SHORT).show();
                }
            });
        }

        @JavascriptInterface
        public void speakWord(String word, String accent, float rate, int reqId) {
            fgAudio.stopCurrent();
            speakExec.execute(() -> {
                boolean ok = fgAudio.speakWordBlocking(word, accent, rate);
                notifySpeakDone(reqId, ok);
            });
        }

        @JavascriptInterface
        public void speakText(String text, String lang, float rate, int reqId) {
            fgAudio.stopCurrent();
            speakExec.execute(() -> {
                boolean ok = fgAudio.speakTextBlocking(text, lang, rate);
                notifySpeakDone(reqId, ok);
            });
        }

        @JavascriptInterface
        public void stopSpeak() {
            fgAudio.stopCurrent();
        }

        @JavascriptInterface
        public void startEarGrind(String queueJson, String cfgJson) {
            fgAudio.stopCurrent();
            dispatchEarGrindIntent(EarGrindService.ACTION_START, queueJson, cfgJson);
        }

        @JavascriptInterface
        public void pauseEarGrind() {
            dispatchEarGrindIntent(EarGrindService.ACTION_PAUSE, null, null);
        }

        @JavascriptInterface
        public void resumeEarGrind() {
            fgAudio.stopCurrent();
            dispatchEarGrindIntent(EarGrindService.ACTION_RESUME, null, null);
        }

        @JavascriptInterface
        public void stopEarGrind() {
            dispatchEarGrindIntent(EarGrindService.ACTION_STOP, null, null);
        }

        @JavascriptInterface
        public void earGrindNext() {
            dispatchEarGrindIntent(EarGrindService.ACTION_NEXT, null, null);
        }

        @JavascriptInterface
        public void earGrindPrev() {
            dispatchEarGrindIntent(EarGrindService.ACTION_PREV, null, null);
        }

        @JavascriptInterface
        public String getEarGrindState() {
            return EarGrindService.getLastStateJson();
        }

        @JavascriptInterface
        public void discoverDesktop(String pairCode, int reqId) {
            netExec.execute(() -> {
                String foundJson = "";
                String cleanCode = pairCode != null ? pairCode.replaceAll("[^0-9]", "") : "";
                if (!cleanCode.isEmpty()) {
                    DatagramSocket sock = null;
                    try {
                        sock = new DatagramSocket();
                        sock.setBroadcast(true);
                        sock.setSoTimeout(1100);
                        byte[] msg = ("CET6_WORDFLOW_DISCOVER:" + cleanCode).getBytes(StandardCharsets.UTF_8);
                        DatagramPacket pkt = new DatagramPacket(
                                msg, msg.length, InetAddress.getByName("255.255.255.255"), 48765);
                        sock.send(pkt);
                        byte[] buf = new byte[1024];
                        DatagramPacket resp = new DatagramPacket(buf, buf.length);
                        sock.receive(resp);
                        String txt = new String(resp.getData(), 0, resp.getLength(), StandardCharsets.UTF_8).trim();
                        if (txt.startsWith("{") && txt.contains("CET6-WordFlow")) {
                            foundJson = txt;
                        }
                    } catch (Exception ignored) {
                    } finally {
                        if (sock != null) {
                            try { sock.close(); } catch (Exception ignored) {}
                        }
                    }
                }
                final String result = foundJson;
                runOnUiThread(() -> {
                    if (webView != null) {
                        webView.evaluateJavascript(
                                "window.__androidDiscoverDone && window.__androidDiscoverDone(" + reqId + "," + JSONObject.quote(result) + ");",
                                null
                        );
                    }
                });
            });
        }

        @JavascriptInterface
        public void syncWithDesktop(String baseUrl, String pairCode, String localProgressJson, int reqId) {
            netExec.execute(() -> {
                boolean ok = false;
                String payload = "";
                HttpURLConnection conn = null;
                try {
                    String cleanBase = baseUrl != null ? baseUrl.trim().replaceAll("/+$", "") : "";
                    if (!cleanBase.startsWith("http://") && !cleanBase.startsWith("https://")) {
                        cleanBase = "http://" + cleanBase;
                    }
                    String cleanCode = pairCode != null ? pairCode.trim() : "";
                    URL url = new URL(cleanBase + "/api/sync/merge");
                    conn = (HttpURLConnection) url.openConnection();
                    conn.setRequestMethod("POST");
                    conn.setConnectTimeout(2200);
                    conn.setReadTimeout(4500);
                    conn.setDoOutput(true);
                    conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    conn.setRequestProperty("X-Sync-Pair", cleanCode);
                    byte[] bodyBytes = (localProgressJson != null ? localProgressJson : "{}").getBytes(StandardCharsets.UTF_8);
                    conn.setFixedLengthStreamingMode(bodyBytes.length);
                    try (OutputStream os = conn.getOutputStream()) {
                        os.write(bodyBytes);
                    }
                    int code = conn.getResponseCode();
                    InputStream is = code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream();
                    ByteArrayOutputStream bos = new ByteArrayOutputStream();
                    if (is != null) {
                        byte[] buf = new byte[4096];
                        int n;
                        while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
                        is.close();
                    }
                    payload = new String(bos.toByteArray(), StandardCharsets.UTF_8);
                    ok = (code == 200);
                } catch (Exception e) {
                    payload = e.getMessage() != null ? e.getMessage() : "连接超时";
                } finally {
                    if (conn != null) conn.disconnect();
                }
                final boolean fOk = ok;
                final String fPayload = payload;
                runOnUiThread(() -> {
                    if (webView != null) {
                        webView.evaluateJavascript(
                                "window.__androidSyncDone && window.__androidSyncDone(" + reqId + "," + fOk + "," + JSONObject.quote(fPayload) + ");",
                                null
                        );
                    }
                });
            });
        }

        @JavascriptInterface
        public String getAppVersionInfo() {
            try {
                PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
                long vCode = Build.VERSION.SDK_INT >= Build.VERSION_CODES.P ? pi.getLongVersionCode() : pi.versionCode;
                JSONObject obj = new JSONObject();
                obj.put("versionCode", vCode);
                obj.put("versionName", pi.versionName != null ? pi.versionName : "2.1.0");
                obj.put("package", getPackageName());
                return obj.toString();
            } catch (Exception e) {
                return "{\"versionCode\":210,\"versionName\":\"2.1.0\",\"package\":\"com.cet6.wordflow\"}";
            }
        }

        @JavascriptInterface
        public void checkAppUpdate(String sourceUrl, int reqId) {
            updateExec.execute(() -> {
                JSONObject out = new JSONObject();
                try {
                    String normalized = normalizeUpdateSourceUrl(sourceUrl);
                    if (normalized.isEmpty()) {
                        out.put("ok", false);
                        out.put("error", "未配置更新源地址（请先连接电脑或输入 GitHub 仓库地址）");
                    } else {
                        String body = httpGetTextWithRedirects(normalized, 6);
                        JSONObject raw = new JSONObject(body);
                        out = parseUpdateManifest(raw, normalized);
                    }
                } catch (Exception e) {
                    try {
                        out.put("ok", false);
                        out.put("error", e.getMessage() != null ? e.getMessage() : "检查更新失败");
                    } catch (Exception ignored) {}
                }
                final String jsonStr = out.toString();
                runOnUiThread(() -> {
                    if (webView != null) {
                        webView.evaluateJavascript(
                                "window.__androidUpdateCheckDone && window.__androidUpdateCheckDone(" + reqId + "," + JSONObject.quote(jsonStr) + ");",
                                null
                        );
                    }
                });
            });
        }

        @JavascriptInterface
        public void downloadAndInstallUpdate(String downloadUrl, String expectedSha256) {
            updateExec.execute(() -> {
                File apkFile = ApkFileProvider.getUpdateApkFile(MainActivity.this);
                File partFile = new File(apkFile.getParentFile(), "update.apk.part");
                HttpURLConnection conn = null;
                try {
                    if (downloadUrl == null || downloadUrl.trim().isEmpty()) {
                        emitUpdateProgress(-1, 0L, 0L, "安装包下载地址为空");
                        return;
                    }
                    emitUpdateProgress(1, 0L, 0L, "正在连接下载安装包...");
                    conn = openFollowingRedirects(downloadUrl.trim(), 6, "application/vnd.android.package-archive, application/octet-stream, */*", 8000, 30000);
                    int code = conn.getResponseCode();
                    if (code < 200 || code >= 300) {
                        emitUpdateProgress(-1, 0L, 0L, "下载失败 (HTTP " + code + ")");
                        return;
                    }
                    long total = conn.getContentLengthLong();
                    MessageDigest md = MessageDigest.getInstance("SHA-256");
                    long downloaded = 0L;
                    long lastEmitMs = 0L;
                    byte[] buf = new byte[16384];
                    try (InputStream is = conn.getInputStream();
                         FileOutputStream fos = new FileOutputStream(partFile)) {
                        int n;
                        while ((n = is.read(buf)) > 0) {
                            fos.write(buf, 0, n);
                            md.update(buf, 0, n);
                            downloaded += n;
                            long now = System.currentTimeMillis();
                            if (now - lastEmitMs >= 140) {
                                lastEmitMs = now;
                                int pct = total > 0 ? (int) Math.min(99, (downloaded * 100L) / total) : 50;
                                emitUpdateProgress(pct, downloaded, total, "正在下载安装包...");
                            }
                        }
                    }
                    String wantSha = expectedSha256 != null ? expectedSha256.trim().toLowerCase(Locale.US) : "";
                    if (!wantSha.isEmpty()) {
                        byte[] digest = md.digest();
                        StringBuilder sb = new StringBuilder();
                        for (byte b : digest) {
                            sb.append(String.format(Locale.US, "%02x", b));
                        }
                        if (!wantSha.equals(sb.toString())) {
                            partFile.delete();
                            emitUpdateProgress(-1, 0L, 0L, "安装包 SHA-256 校验未通过，已中止安装");
                            return;
                        }
                    }
                    if (apkFile.exists()) apkFile.delete();
                    if (!partFile.renameTo(apkFile)) {
                        emitUpdateProgress(-1, 0L, 0L, "无法保存更新包到缓存目录");
                        return;
                    }
                    emitUpdateProgress(100, downloaded, total > 0 ? total : downloaded, "下载校验完成，正在调起安装器...");
                    runOnUiThread(MainActivity.this::launchApkInstaller);
                } catch (Exception e) {
                    if (partFile.exists()) partFile.delete();
                    emitUpdateProgress(-1, 0L, 0L, "下载更新出错：" + (e.getMessage() != null ? e.getMessage() : "网络异常"));
                } finally {
                    if (conn != null) conn.disconnect();
                }
            });
        }
    }

    private String normalizeUpdateSourceUrl(String raw) {
        if (raw == null) return "";
        String s = raw.trim();
        if (s.isEmpty()) return "";
        if (s.matches("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")) {
            return "https://api.github.com/repos/" + s + "/releases/latest";
        }
        Matcher ghUrl = Pattern.compile("^https?://github\\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)(?:/.*)?$").matcher(s);
        if (ghUrl.matches()) {
            String repo = ghUrl.group(2).replaceAll("\\.git$", "");
            return "https://api.github.com/repos/" + ghUrl.group(1) + "/" + repo + "/releases/latest";
        }
        if (!s.startsWith("http://") && !s.startsWith("https://")) {
            s = "http://" + s;
        }
        if (s.contains("/api/app/latest") || s.contains("api.github.com/repos/") || s.endsWith(".json")) {
            return s;
        }
        return s.replaceAll("/+$", "") + "/api/app/latest";
    }

    private HttpURLConnection openFollowingRedirects(String urlStr, int maxRedirects, String accept, int connectMs, int readMs) throws Exception {
        String cur = urlStr;
        for (int i = 0; i <= maxRedirects; i++) {
            HttpURLConnection conn = (HttpURLConnection) new URL(cur).openConnection();
            conn.setInstanceFollowRedirects(false);
            conn.setConnectTimeout(connectMs);
            conn.setReadTimeout(readMs);
            conn.setRequestMethod("GET");
            conn.setRequestProperty("User-Agent", "CET6-WordFlow-Android");
            if (accept != null && !accept.isEmpty()) conn.setRequestProperty("Accept", accept);
            int code = conn.getResponseCode();
            if (code == 301 || code == 302 || code == 303 || code == 307 || code == 308) {
                String loc = conn.getHeaderField("Location");
                conn.disconnect();
                if (loc == null || loc.isEmpty()) throw new RuntimeException("重定向地址无效");
                cur = new URL(new URL(cur), loc).toString();
                continue;
            }
            return conn;
        }
        throw new RuntimeException("重定向次数过多");
    }

    private String httpGetTextWithRedirects(String urlStr, int maxRedirects) throws Exception {
        HttpURLConnection conn = null;
        try {
            conn = openFollowingRedirects(urlStr, maxRedirects, "application/vnd.github+json, application/json", 6000, 10000);
            int code = conn.getResponseCode();
            InputStream is = code >= 200 && code < 300 ? conn.getInputStream() : conn.getErrorStream();
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            if (is != null) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
                is.close();
            }
            String txt = new String(bos.toByteArray(), StandardCharsets.UTF_8);
            if (code < 200 || code >= 300) {
                throw new RuntimeException("HTTP " + code + (code == 404 ? "（未找到 Release 或更新文件）" : ""));
            }
            return txt;
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    private JSONObject parseUpdateManifest(JSONObject raw, String sourceUrl) throws Exception {
        JSONObject out = new JSONObject();
        // GitHub Releases API format
        if (raw.has("tag_name") && raw.has("assets")) {
            String tag = raw.optString("tag_name", "").replaceFirst("^[vV]", "").trim();
            String body = raw.optString("body", "");
            JSONArray assets = raw.optJSONArray("assets");
            String apkUrl = "";
            long apkSize = 0L;
            if (assets != null) {
                for (int i = 0; i < assets.length(); i++) {
                    JSONObject a = assets.optJSONObject(i);
                    if (a == null) continue;
                    String name = a.optString("name", "");
                    if (name.toLowerCase(Locale.US).endsWith(".apk")) {
                        apkUrl = a.optString("browser_download_url", "");
                        apkSize = a.optLong("size", 0L);
                        break;
                    }
                }
            }
            if (apkUrl.isEmpty()) {
                out.put("ok", false);
                out.put("error", "GitHub 最新 Release 中未找到 .apk 安装包");
                return out;
            }
            long vCode = 0L;
            Matcher vc = Pattern.compile("versionCode\\s*[:=]\\s*(\\d+)").matcher(body);
            if (vc.find()) {
                vCode = Long.parseLong(vc.group(1));
            } else {
                String[] parts = tag.replaceAll("[^0-9.]", "").split("\\.");
                int maj = parts.length > 0 && !parts[0].isEmpty() ? Integer.parseInt(parts[0]) : 0;
                int min = parts.length > 1 && !parts[1].isEmpty() ? Integer.parseInt(parts[1]) : 0;
                int pat = parts.length > 2 && !parts[2].isEmpty() ? Integer.parseInt(parts[2]) : 0;
                vCode = maj * 100L + min * 10L + pat;
            }
            String sha = "";
            Matcher sh = Pattern.compile("sha256\\s*[:=]\\s*([A-Fa-f0-9]{64})").matcher(body);
            if (sh.find()) sha = sh.group(1).toLowerCase(Locale.US);

            out.put("ok", true);
            out.put("available", true);
            out.put("source", "github");
            out.put("versionCode", vCode);
            out.put("versionName", tag.isEmpty() ? "0.0.0" : tag);
            out.put("apkSize", apkSize);
            out.put("sha256", sha);
            out.put("downloadUrl", apkUrl);
            out.put("releaseNotes", body.isEmpty() ? raw.optString("name", "") : body.trim());
            out.put("builtAt", raw.optString("published_at", ""));
            return out;
        }

        // Standard LAN / android_latest.json format
        boolean avail = raw.optBoolean("available", raw.has("downloadUrl") || raw.has("downloadPath"));
        String dlUrl = raw.optString("downloadUrl", "").trim();
        if (dlUrl.isEmpty()) {
            String dlPath = raw.optString("downloadPath", "").trim();
            if (!dlPath.isEmpty()) {
                dlUrl = new URL(new URL(sourceUrl), dlPath).toString();
            }
        }
        out.put("ok", true);
        out.put("available", avail && !dlUrl.isEmpty());
        out.put("source", sourceUrl.contains("github") ? "cloud" : "lan");
        out.put("versionCode", raw.optLong("versionCode", 0L));
        out.put("versionName", raw.optString("versionName", ""));
        out.put("apkSize", raw.optLong("apkSize", 0L));
        out.put("sha256", raw.optString("sha256", ""));
        out.put("downloadUrl", dlUrl);
        out.put("releaseNotes", raw.optString("releaseNotes", ""));
        out.put("builtAt", raw.optString("builtAt", ""));
        return out;
    }

    private void notifySpeakDone(int reqId, boolean ok) {
        runOnUiThread(() -> {
            if (webView != null) {
                webView.evaluateJavascript(
                        "window.__androidSpeakDone && window.__androidSpeakDone(" + reqId + "," + ok + ");",
                        null
                );
            }
        });
    }
}

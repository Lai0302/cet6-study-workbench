package com.cet6.wordflow;

import android.content.Context;
import android.content.res.AssetManager;
import android.webkit.WebResourceResponse;

import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;

public final class AssetMime {
    public static final String VIRTUAL_HOST = "wordflow.local";

    private AssetMime() {}

    public static WebResourceResponse openAssetResponse(Context ctx, String rawPath) {
        if (rawPath == null || rawPath.isEmpty() || "/".equals(rawPath)) {
            rawPath = "/index.html";
        }
        // Map /api/book directly to bundled JSON
        String rel;
        if ("/api/book".equals(rawPath)) {
            rel = "www/data/book_data.json";
        } else {
            rel = "www/" + (rawPath.startsWith("/") ? rawPath.substring(1) : rawPath);
        }

        AssetManager am = ctx.getAssets();
        // Transparent PNG -> WebP substitution for ultra-slim APK mindmaps/guides
        if (rel.toLowerCase(Locale.ROOT).endsWith(".png")) {
            String webpRel = rel.substring(0, rel.length() - 4) + ".webp";
            try {
                InputStream is = am.open(webpRel);
                return new WebResourceResponse("image/webp", null, is);
            } catch (IOException ignored) {
                // fall back to original png
            }
        }

        try {
            InputStream is = am.open(rel);
            String mime = guessMime(rel);
            String enc = isTextMime(mime) ? "UTF-8" : null;
            return new WebResourceResponse(mime, enc, is);
        } catch (IOException e) {
            return null;
        }
    }

    private static String guessMime(String path) {
        String low = path.toLowerCase(Locale.ROOT);
        if (low.endsWith(".html")) return "text/html";
        if (low.endsWith(".js")) return "application/javascript";
        if (low.endsWith(".css")) return "text/css";
        if (low.endsWith(".json")) return "application/json";
        if (low.endsWith(".webp")) return "image/webp";
        if (low.endsWith(".png")) return "image/png";
        if (low.endsWith(".jpg") || low.endsWith(".jpeg")) return "image/jpeg";
        if (low.endsWith(".svg")) return "image/svg+xml";
        if (low.endsWith(".mp3")) return "audio/mpeg";
        return "application/octet-stream";
    }

    private static boolean isTextMime(String mime) {
        return mime.startsWith("text/")
                || "application/javascript".equals(mime)
                || "application/json".equals(mime)
                || "image/svg+xml".equals(mime);
    }
}

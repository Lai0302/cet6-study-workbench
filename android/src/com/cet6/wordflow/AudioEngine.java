package com.cet6.wordflow;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.media.PlaybackParams;
import android.os.Build;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

public class AudioEngine {
    private final Context ctx;
    private final File wordCacheDir;
    private TextToSpeech tts;
    private final CountDownLatch ttsInitLatch = new CountDownLatch(1);
    private volatile boolean ttsReady = false;

    private final Object playLock = new Object();
    private volatile MediaPlayer activePlayer = null;
    private volatile CountDownLatch activeLatch = null;
    private volatile boolean activeResult = false;
    private final AtomicInteger uttSeq = new AtomicInteger(1);

    public AudioEngine(Context context) {
        this.ctx = context.getApplicationContext();
        this.wordCacheDir = new File(this.ctx.getFilesDir(), "audio_cache/words");
        this.tts = new TextToSpeech(this.ctx, status -> {
            if (status == TextToSpeech.SUCCESS) {
                ttsReady = true;
                tts.setAudioAttributes(new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build());
                tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                    @Override
                    public void onStart(String utteranceId) {}

                    @Override
                    public void onDone(String utteranceId) {
                        releaseLatch(true);
                    }

                    @Override
                    public void onError(String utteranceId) {
                        releaseLatch(false);
                    }

                    @Override
                    public void onStop(String utteranceId, boolean interrupted) {
                        releaseLatch(false);
                    }
                });
            }
            ttsInitLatch.countDown();
        });
    }

    private void releaseLatch(boolean ok) {
        CountDownLatch l;
        synchronized (playLock) {
            activeResult = ok;
            l = activeLatch;
            activeLatch = null;
        }
        if (l != null) l.countDown();
    }

    public void stopCurrent() {
        MediaPlayer mp;
        CountDownLatch l;
        synchronized (playLock) {
            mp = activePlayer;
            activePlayer = null;
            activeResult = false;
            l = activeLatch;
            activeLatch = null;
        }
        if (mp != null) {
            try { mp.stop(); } catch (Exception ignored) {}
            try { mp.release(); } catch (Exception ignored) {}
        }
        if (ttsReady && tts != null) {
            try { tts.stop(); } catch (Exception ignored) {}
        }
        if (l != null) l.countDown();
    }

    public void release() {
        stopCurrent();
        if (tts != null) {
            try { tts.shutdown(); } catch (Exception ignored) {}
            tts = null;
        }
    }

    public boolean speakWordBlocking(String rawWord, String accent, float rate) {
        String clean = cleanWord(rawWord);
        if (clean.isEmpty()) return false;
        String acc = "uk".equalsIgnoreCase(accent) ? "uk" : "us";

        if (clean.matches("[A-Za-z'\\-]+")) {
            File mp3 = getOrDownloadYoudaoWord(clean, acc);
            if (mp3 != null && mp3.isFile() && mp3.length() > 500) {
                if (playFileBlocking(mp3, rate)) return true;
            }
        }
        return speakTextBlocking(clean, "uk".equals(acc) ? "en-GB" : "en-US", rate);
    }

    public boolean speakTextBlocking(String text, String langTag, float rate) {
        if (text == null || text.trim().isEmpty()) return false;
        try {
            ttsInitLatch.await(3, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
        if (!ttsReady || tts == null) return false;

        Locale loc;
        if ("zh-CN".equalsIgnoreCase(langTag) || "zh".equalsIgnoreCase(langTag)) {
            loc = Locale.SIMPLIFIED_CHINESE;
        } else if ("en-GB".equalsIgnoreCase(langTag)) {
            loc = Locale.UK;
        } else {
            loc = Locale.US;
        }

        int res = tts.setLanguage(loc);
        if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
            if (!loc.equals(Locale.SIMPLIFIED_CHINESE)) {
                tts.setLanguage(Locale.US);
            }
        }
        float clampedRate = Math.max(0.55f, Math.min(1.6f, rate));
        tts.setSpeechRate(clampedRate);

        CountDownLatch latch = new CountDownLatch(1);
        synchronized (playLock) {
            activeLatch = latch;
            activeResult = false;
        }
        String uttId = "wf_" + uttSeq.incrementAndGet();
        int ok = tts.speak(text.trim(), TextToSpeech.QUEUE_FLUSH, null, uttId);
        if (ok != TextToSpeech.SUCCESS) {
            releaseLatch(false);
            return false;
        }
        try {
            latch.await(25, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            stopCurrent();
            return false;
        }
        return activeResult;
    }

    private boolean playFileBlocking(File file, float rate) {
        MediaPlayer mp = new MediaPlayer();
        CountDownLatch latch = new CountDownLatch(1);
        synchronized (playLock) {
            activePlayer = mp;
            activeLatch = latch;
            activeResult = false;
        }
        try {
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            mp.setDataSource(file.getAbsolutePath());
            mp.setOnCompletionListener(p -> releaseLatch(true));
            mp.setOnErrorListener((p, what, extra) -> {
                releaseLatch(false);
                return true;
            });
            mp.prepare();
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                try {
                    PlaybackParams params = mp.getPlaybackParams();
                    params.setSpeed(Math.max(0.65f, Math.min(1.5f, rate)));
                    mp.setPlaybackParams(params);
                } catch (Exception ignored) {}
            }
            mp.start();
            latch.await(15, TimeUnit.SECONDS);
            return activeResult;
        } catch (Exception e) {
            releaseLatch(false);
            return false;
        } finally {
            synchronized (playLock) {
                if (activePlayer == mp) activePlayer = null;
            }
            try { mp.release(); } catch (Exception ignored) {}
        }
    }

    private File getOrDownloadYoudaoWord(String word, String accent) {
        try {
            File dir = new File(wordCacheDir, accent);
            if (!dir.exists()) dir.mkdirs();
            String key = sha1(accent + ":" + word.toLowerCase(Locale.ROOT));
            File target = new File(dir, key + ".mp3");
            if (target.isFile() && target.length() > 500) {
                return target;
            }
            int t = "uk".equals(accent) ? 1 : 2;
            String urlStr = "https://dict.youdao.com/dictvoice?audio="
                    + URLEncoder.encode(word, "UTF-8") + "&type=" + t;
            HttpURLConnection conn = (HttpURLConnection) new URL(urlStr).openConnection();
            conn.setConnectTimeout(2500);
            conn.setReadTimeout(3000);
            conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36");
            if (conn.getResponseCode() != 200) {
                conn.disconnect();
                return null;
            }
            String ct = conn.getContentType();
            if (ct != null && (ct.toLowerCase(Locale.ROOT).contains("html") || ct.toLowerCase(Locale.ROOT).contains("text"))) {
                conn.disconnect();
                return null;
            }
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            try (InputStream is = conn.getInputStream()) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            } finally {
                conn.disconnect();
            }
            byte[] bytes = bos.toByteArray();
            if (bytes.length < 900) return null;
            File tmp = new File(dir, key + ".tmp");
            try (FileOutputStream fos = new FileOutputStream(tmp)) {
                fos.write(bytes);
            }
            if (!tmp.renameTo(target)) {
                target.delete();
                tmp.renameTo(target);
            }
            return target;
        } catch (Exception e) {
            return null;
        }
    }

    private static String cleanWord(String raw) {
        if (raw == null) return "";
        String s = raw.trim();
        int slash = s.indexOf('/');
        if (slash >= 0) s = s.substring(0, slash).trim();
        s = s.replaceAll("\\(([^)]+)\\)", "$1");
        s = s.replaceAll("[^A-Za-z0-9'\\-\\s.]", "");
        s = s.replaceAll("\\s+", " ").trim();
        return s;
    }

    private static String sha1(String input) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-1");
        byte[] dig = md.digest(input.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder(dig.length * 2);
        for (byte b : dig) sb.append(String.format("%02x", b & 0xff));
        return sb.toString();
    }
}

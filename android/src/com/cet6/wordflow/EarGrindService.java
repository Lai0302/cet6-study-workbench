package com.cet6.wordflow;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

public class EarGrindService extends Service {
    public static final String ACTION_START = "com.cet6.wordflow.EG_START";
    public static final String ACTION_PAUSE = "com.cet6.wordflow.EG_PAUSE";
    public static final String ACTION_RESUME = "com.cet6.wordflow.EG_RESUME";
    public static final String ACTION_TOGGLE = "com.cet6.wordflow.EG_TOGGLE";
    public static final String ACTION_STOP = "com.cet6.wordflow.EG_STOP";
    public static final String ACTION_NEXT = "com.cet6.wordflow.EG_NEXT";
    public static final String ACTION_PREV = "com.cet6.wordflow.EG_PREV";

    public static final String EXTRA_QUEUE = "queue";
    public static final String EXTRA_CONFIG = "config";

    private static final String CHANNEL_ID = "cet6_eargrind_channel";
    private static final int NOTIF_ID = 1001;

    public interface StateListener {
        void onEarGrindState(String stateJson);
    }

    private static volatile StateListener stateListener = null;
    private static volatile String lastStateJson = "{\"playing\":false,\"paused\":false,\"index\":0,\"phase\":\"准备就绪\",\"remainingSec\":0}";
    private static volatile String pendingQueueJson = null;
    private static volatile String pendingConfigJson = null;

    public static void setPendingStartPayload(String qJson, String cJson) {
        pendingQueueJson = qJson;
        pendingConfigJson = cJson;
    }

    public static void setStateListener(StateListener l) {
        stateListener = l;
        if (l != null && lastStateJson != null) {
            l.onEarGrindState(lastStateJson);
        }
    }

    public static String getLastStateJson() {
        return lastStateJson;
    }

    private static final class QueueItem {
        String kind;
        String word;
        String phonetic;
        String meaning;
        String meaningSpeech;
        String exampleEn;
        String exampleCn;
        String sub;
    }

    private AudioEngine audioEngine;
    private AudioManager audioManager;
    private AudioFocusRequest focusRequest;
    private MediaSession mediaSession;
    private PowerManager.WakeLock wakeLock;

    private final List<QueueItem> queue = new ArrayList<>();
    private volatile int curIndex = 0;
    private volatile boolean playing = false;
    private volatile boolean paused = false;
    private volatile boolean pausedByFocusLoss = false;
    private volatile String curPhase = "准备就绪";

    private volatile String mode = "uk_us_cn_ex";
    private volatile int repeat = 2;
    private volatile float rate = 1.0f;
    private volatile String accent = "us";
    private volatile long sleepDeadlineMs = 0L;

    private final AtomicInteger runGen = new AtomicInteger(0);
    private Thread workerThread = null;

    @Override
    public void onCreate() {
        super.onCreate();
        audioEngine = new AudioEngine(this);
        audioManager = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
        if (pm != null) {
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "CET6WordFlow:EarGrindWakeLock");
            wakeLock.setReferenceCounted(false);
        }
        ensureChannel();
        initMediaSession();
    }

    private void ensureChannel() {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    CHANNEL_ID,
                    "六级磨耳朵后台播报",
                    NotificationManager.IMPORTANCE_LOW
            );
            ch.setDescription("锁屏和切换应用时持续播报六级单词、释义和真题听力");
            ch.setShowBadge(false);
            ch.setSound(null, null);
            nm.createNotificationChannel(ch);
        }
    }

    private void initMediaSession() {
        mediaSession = new MediaSession(this, "CET6EarGrind");
        mediaSession.setCallback(new MediaSession.Callback() {
            @Override
            public void onPlay() {
                resumePlayback();
            }

            @Override
            public void onPause() {
                pausePlayback(false);
            }

            @Override
            public void onSkipToNext() {
                stepBy(1);
            }

            @Override
            public void onSkipToPrevious() {
                stepBy(-1);
            }

            @Override
            public void onStop() {
                stopAllAndFinish();
            }
        });
        mediaSession.setActive(true);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent == null || intent.getAction() == null) return START_NOT_STICKY;
        String act = intent.getAction();

        if (ACTION_START.equals(act)) {
            String qJson = pendingQueueJson != null ? pendingQueueJson : intent.getStringExtra(EXTRA_QUEUE);
            String cJson = pendingConfigJson != null ? pendingConfigJson : intent.getStringExtra(EXTRA_CONFIG);
            pendingQueueJson = null;
            pendingConfigJson = null;
            if (parseQueueAndConfig(qJson, cJson)) {
                startFreshPlayback();
            }
        } else if (ACTION_PAUSE.equals(act)) {
            pausePlayback(false);
        } else if (ACTION_RESUME.equals(act)) {
            resumePlayback();
        } else if (ACTION_TOGGLE.equals(act)) {
            if (playing && !paused) pausePlayback(false);
            else resumePlayback();
        } else if (ACTION_NEXT.equals(act)) {
            stepBy(1);
        } else if (ACTION_PREV.equals(act)) {
            stepBy(-1);
        } else if (ACTION_STOP.equals(act)) {
            stopAllAndFinish();
        }
        return START_NOT_STICKY;
    }

    private boolean parseQueueAndConfig(String qJson, String cJson) {
        try {
            JSONArray arr = new JSONArray(qJson != null ? qJson : "[]");
            synchronized (queue) {
                queue.clear();
                for (int i = 0; i < arr.length(); i++) {
                    JSONObject o = arr.getJSONObject(i);
                    QueueItem it = new QueueItem();
                    it.kind = o.optString("kind", "word");
                    it.word = o.optString("word", "");
                    it.phonetic = o.optString("phonetic", "");
                    it.meaning = o.optString("meaning", "");
                    it.meaningSpeech = o.optString("meaningSpeech", "");
                    it.exampleEn = o.optString("exampleEn", "");
                    it.exampleCn = o.optString("exampleCn", "");
                    it.sub = o.optString("sub", "");
                    queue.add(it);
                }
            }
            if (queue.isEmpty()) return false;

            JSONObject cfg = new JSONObject(cJson != null ? cJson : "{}");
            mode = cfg.optString("mode", "en_cn");
            repeat = Math.max(1, Math.min(3, cfg.optInt("repeat", 2)));
            rate = (float) Math.max(0.7, Math.min(1.5, cfg.optDouble("rate", 1.0)));
            accent = cfg.optString("accent", "us");
            int sleepMin = cfg.optInt("sleepMin", 0);
            sleepDeadlineMs = sleepMin > 0 ? (System.currentTimeMillis() + sleepMin * 60_000L) : 0L;
            int startIdx = cfg.optInt("startIndex", 0);
            curIndex = Math.max(0, Math.min(queue.size() - 1, startIdx));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private void startFreshPlayback() {
        playing = true;
        paused = false;
        pausedByFocusLoss = false;
        curPhase = "🎧 后台磨耳朵运行中";
        requestFocus();
        acquireWakeLock();
        promoteForeground();
        launchWorker();
    }

    private void resumePlayback() {
        if (queue.isEmpty()) return;
        playing = true;
        paused = false;
        pausedByFocusLoss = false;
        curPhase = "🎧 继续磨耳朵";
        requestFocus();
        acquireWakeLock();
        promoteForeground();
        launchWorker();
    }

    private void pausePlayback(boolean fromFocusLoss) {
        if (!playing) return;
        paused = true;
        pausedByFocusLoss = fromFocusLoss;
        curPhase = "⏸ 已暂停";
        runGen.incrementAndGet();
        audioEngine.stopCurrent();
        releaseWakeLock();
        updateNotificationAndSession();
        emitState();
    }

    private void stepBy(int delta) {
        if (queue.isEmpty()) return;
        int sz = queue.size();
        curIndex = ((curIndex + delta) % sz + sz) % sz;
        if (playing && !paused) {
            launchWorker();
        } else {
            updateNotificationAndSession();
            emitState();
        }
    }

    private void stopAllAndFinish() {
        playing = false;
        paused = false;
        pausedByFocusLoss = false;
        sleepDeadlineMs = 0L;
        curPhase = "准备就绪";
        runGen.incrementAndGet();
        audioEngine.stopCurrent();
        abandonFocus();
        releaseWakeLock();
        emitState();
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
    }

    private void launchWorker() {
        final int myGen = runGen.incrementAndGet();
        audioEngine.stopCurrent();
        workerThread = new Thread(() -> runLoop(myGen), "EarGrindWorker-" + myGen);
        workerThread.start();
    }

    private void runLoop(int gen) {
        while (gen == runGen.get() && playing && !paused) {
            if (sleepDeadlineMs > 0 && System.currentTimeMillis() >= sleepDeadlineMs) {
                stopAllAndFinish();
                return;
            }
            QueueItem item;
            int total;
            synchronized (queue) {
                total = queue.size();
                if (total == 0) break;
                if (curIndex < 0 || curIndex >= total) curIndex = 0;
                item = queue.get(curIndex);
            }

            updateNotificationAndSession();
            emitState();

            if ("listening".equals(item.kind)) {
                curPhase = "🎙 精听真题音频";
                emitState();
                audioEngine.speakTextBlocking(item.exampleEn, "uk".equals(accent) ? "en-GB" : "en-US", rate);
                if (!waitSleep(550, gen)) break;
            } else if ("uk_us_cn_ex".equals(mode)) {
                curPhase = "🇬🇧 英音朗读";
                emitState();
                audioEngine.speakWordBlocking(item.word, "uk", rate);
                if (!waitSleep(280, gen)) break;

                curPhase = "🇺🇸 美音朗读";
                emitState();
                audioEngine.speakWordBlocking(item.word, "us", rate);
                if (!waitSleep(280, gen)) break;

                if (item.meaningSpeech != null && !item.meaningSpeech.isEmpty()) {
                    curPhase = "🇨🇳 中文释义";
                    emitState();
                    audioEngine.speakTextBlocking(item.meaningSpeech, "zh-CN", Math.min(1.25f, rate + 0.05f));
                    if (!waitSleep(320, gen)) break;
                }

                if (item.exampleEn != null && !item.exampleEn.isEmpty()) {
                    curPhase = "📖 场景例句";
                    emitState();
                    audioEngine.speakTextBlocking(item.exampleEn, "uk".equals(accent) ? "en-GB" : "en-US", rate);
                }
                if (!waitSleep(900L, gen)) break;
            } else {
                for (int r = 0; r < repeat; r++) {
                    if (gen != runGen.get() || !playing || paused) break;
                    curPhase = "🔊 单词 (" + (r + 1) + "/" + repeat + ")";
                    emitState();
                    audioEngine.speakWordBlocking(item.word, accent, rate);
                    if (r + 1 < repeat && !waitSleep(380, gen)) break;
                }
                if (gen != runGen.get() || !playing || paused) break;

                if (("en_cn".equals(mode) || "en_cn_ex".equals(mode))
                        && item.meaningSpeech != null && !item.meaningSpeech.isEmpty()) {
                    if (!waitSleep(240, gen)) break;
                    curPhase = "🇨🇳 中文释义";
                    emitState();
                    audioEngine.speakTextBlocking(item.meaningSpeech, "zh-CN", Math.min(1.25f, rate + 0.05f));
                }
                if (gen != runGen.get() || !playing || paused) break;

                if (("en_cn_ex".equals(mode) || "en_ex".equals(mode))
                        && item.exampleEn != null && !item.exampleEn.isEmpty()) {
                    if (!waitSleep(320, gen)) break;
                    curPhase = "📖 朗读例句";
                    emitState();
                    audioEngine.speakTextBlocking(item.exampleEn, "uk".equals(accent) ? "en-GB" : "en-US", rate);
                }
                if (gen != runGen.get() || !playing || paused) break;

                long gap = "en_only".equals(mode) ? 500L : 850L;
                if (!waitSleep(gap, gen)) break;
            }

            if (gen != runGen.get() || !playing || paused) break;
            curIndex = (curIndex + 1) % total;
        }
    }

    private boolean waitSleep(long ms, int gen) {
        long end = System.currentTimeMillis() + ms;
        while (System.currentTimeMillis() < end) {
            if (gen != runGen.get() || !playing || paused) return false;
            if (sleepDeadlineMs > 0 && System.currentTimeMillis() >= sleepDeadlineMs) return false;
            try {
                Thread.sleep(Math.min(100, Math.max(10, end - System.currentTimeMillis())));
            } catch (InterruptedException e) {
                return false;
            }
        }
        return gen == runGen.get() && playing && !paused;
    }

    private void promoteForeground() {
        Notification notif = buildNotification();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        } else {
            startForeground(NOTIF_ID, notif);
        }
    }

    private void updateNotificationAndSession() {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && playing) {
            nm.notify(NOTIF_ID, buildNotification());
        }
    }

    private Notification buildNotification() {
        QueueItem item = null;
        int total = 0;
        synchronized (queue) {
            total = queue.size();
            if (total > 0 && curIndex >= 0 && curIndex < total) item = queue.get(curIndex);
        }

        String title = item != null
                ? ("listening".equals(item.kind) ? item.phonetic : item.word)
                : "六级磨耳朵";
        String subText = item != null
                ? (item.meaning != null && !item.meaning.isEmpty() ? item.meaning : item.sub)
                : "准备就绪";
        String posLabel = total > 0 ? (" (" + (curIndex + 1) + "/" + total + ")") : "";

        if (mediaSession != null) {
            int pbState = (playing && !paused) ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED;
            long actions = PlaybackState.ACTION_PLAY
                    | PlaybackState.ACTION_PAUSE
                    | PlaybackState.ACTION_PLAY_PAUSE
                    | PlaybackState.ACTION_SKIP_TO_NEXT
                    | PlaybackState.ACTION_SKIP_TO_PREVIOUS
                    | PlaybackState.ACTION_STOP;
            mediaSession.setPlaybackState(new PlaybackState.Builder()
                    .setActions(actions)
                    .setState(pbState, PlaybackState.PLAYBACK_POSITION_UNKNOWN, rate)
                    .build());
            mediaSession.setMetadata(new MediaMetadata.Builder()
                    .putString(MediaMetadata.METADATA_KEY_TITLE, title + posLabel)
                    .putString(MediaMetadata.METADATA_KEY_ARTIST, subText)
                    .putString(MediaMetadata.METADATA_KEY_ALBUM, "六级全能备考台 · 磨耳朵")
                    .build());
        }

        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent contentPi = PendingIntent.getActivity(
                this, 0, openIntent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        PendingIntent prevPi = servicePi(ACTION_PREV, 1);
        PendingIntent togglePi = servicePi(ACTION_TOGGLE, 2);
        PendingIntent nextPi = servicePi(ACTION_NEXT, 3);
        PendingIntent stopPi = servicePi(ACTION_STOP, 4);

        boolean isRunning = playing && !paused;
        Notification.Builder nb = new Notification.Builder(this, CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_lock_silent_mode_off)
                .setContentTitle("🎧 " + title + posLabel)
                .setContentText(subText)
                .setContentIntent(contentPi)
                .setOngoing(isRunning)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(new Notification.Action.Builder(
                        android.R.drawable.ic_media_previous, "上一个", prevPi).build())
                .addAction(new Notification.Action.Builder(
                        isRunning ? android.R.drawable.ic_media_pause : android.R.drawable.ic_media_play,
                        isRunning ? "暂停" : "继续", togglePi).build())
                .addAction(new Notification.Action.Builder(
                        android.R.drawable.ic_media_next, "下一个", nextPi).build())
                .addAction(new Notification.Action.Builder(
                        android.R.drawable.ic_menu_close_clear_cancel, "关闭", stopPi).build());

        if (mediaSession != null) {
            nb.setStyle(new Notification.MediaStyle()
                    .setMediaSession(mediaSession.getSessionToken())
                    .setShowActionsInCompactView(0, 1, 2));
        }
        return nb.build();
    }

    private PendingIntent servicePi(String action, int reqCode) {
        Intent i = new Intent(this, EarGrindService.class);
        i.setAction(action);
        return PendingIntent.getService(
                this, reqCode, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private void emitState() {
        try {
            long remSec = sleepDeadlineMs > 0
                    ? Math.max(0L, (sleepDeadlineMs - System.currentTimeMillis()) / 1000L)
                    : 0L;
            JSONObject obj = new JSONObject();
            obj.put("playing", playing);
            obj.put("paused", paused);
            obj.put("index", curIndex);
            obj.put("phase", curPhase);
            obj.put("remainingSec", remSec);
            String json = obj.toString();
            lastStateJson = json;
            StateListener l = stateListener;
            if (l != null) l.onEarGrindState(json);
        } catch (Exception ignored) {}
    }

    private final AudioManager.OnAudioFocusChangeListener focusListener = focusChange -> {
        if (focusChange == AudioManager.AUDIOFOCUS_LOSS
                || focusChange == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
            if (playing && !paused) pausePlayback(true);
        } else if (focusChange == AudioManager.AUDIOFOCUS_GAIN) {
            if (playing && paused && pausedByFocusLoss) resumePlayback();
        }
    };

    private void requestFocus() {
        if (audioManager == null) return;
        AudioAttributes attrs = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                .build();
        focusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(attrs)
                .setOnAudioFocusChangeListener(focusListener)
                .build();
        audioManager.requestAudioFocus(focusRequest);
    }

    private void abandonFocus() {
        if (audioManager != null && focusRequest != null) {
            audioManager.abandonAudioFocusRequest(focusRequest);
        }
    }

    private void acquireWakeLock() {
        if (wakeLock != null && !wakeLock.isHeld()) {
            wakeLock.acquire(2 * 60 * 60 * 1000L);
        }
    }

    private void releaseWakeLock() {
        if (wakeLock != null && wakeLock.isHeld()) {
            try { wakeLock.release(); } catch (Exception ignored) {}
        }
    }

    @Override
    public void onDestroy() {
        runGen.incrementAndGet();
        playing = false;
        paused = false;
        abandonFocus();
        releaseWakeLock();
        if (audioEngine != null) audioEngine.release();
        if (mediaSession != null) {
            mediaSession.setActive(false);
            mediaSession.release();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

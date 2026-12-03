package com.cet6.wordflow;

import android.content.Context;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;

public final class ProgressStore {
    private static final Object LOCK = new Object();

    private ProgressStore() {}

    public static String load(Context ctx) {
        synchronized (LOCK) {
            File f = new File(ctx.getFilesDir(), "user_progress.json");
            if (!f.isFile()) return "{}";
            try (FileInputStream fis = new FileInputStream(f)) {
                byte[] data = new byte[(int) f.length()];
                int off = 0;
                while (off < data.length) {
                    int n = fis.read(data, off, data.length - off);
                    if (n < 0) break;
                    off += n;
                }
                return new String(data, 0, off, StandardCharsets.UTF_8);
            } catch (Exception e) {
                return "{}";
            }
        }
    }

    public static boolean save(Context ctx, String json) {
        if (json == null) return false;
        synchronized (LOCK) {
            File target = new File(ctx.getFilesDir(), "user_progress.json");
            File tmp = new File(ctx.getFilesDir(), "user_progress.json.tmp");
            try (FileOutputStream fos = new FileOutputStream(tmp)) {
                fos.write(json.getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            } catch (Exception e) {
                tmp.delete();
                return false;
            }
            if (!tmp.renameTo(target)) {
                target.delete();
                return tmp.renameTo(target);
            }
            return true;
        }
    }
}

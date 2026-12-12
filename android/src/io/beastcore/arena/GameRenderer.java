package io.beastcore.arena;

import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.content.res.AssetManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.AudioAttributes;
import android.media.SoundPool;
import android.opengl.GLSurfaceView;
import android.opengl.GLUtils;
import android.util.Log;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

import static android.opengl.GLES30.*;

final class GameRenderer implements GLSurfaceView.Renderer {
    static { System.loadLibrary("beastcore"); }

    private static native void start(int seed, int prefs, int wins);
    private static native void configure(int program, int[] textures);
    private static native int render(float dt, int width, int height, int[] saved);
    static native void windowState(boolean fullscreen);
    static native int key(int code);
    static native int pointer(int event, float x, float y);

    // Indices match core::Layer and core::Sound respectively.
    private static final String[] ART = {"ui.png", "ignis.jpg", "nord.jpg", "titan.jpg", "volt.jpg", "sky.jpg"};
    private static final String[] SFX = {
        "click", "select", "launch", "transform", "smash", "burst", "block", "win", "lose"
    };
    private final ArenaActivity activity;
    private final AssetManager assets;
    private final SharedPreferences prefs;
    private final SoundPool sounds;
    private final int[] samples = new int[SFX.length];
    private final int[] saved = new int[2];
    private int width, height;
    private long lastFrame;
    private boolean ready;

    GameRenderer(ArenaActivity activity) {
        this.activity = activity;
        assets = activity.getAssets();
        prefs = activity.getSharedPreferences("beastcore", 0);
        saved[0] = prefs.getInt("prefs", 4);
        saved[1] = prefs.getInt("wins", 0);
        start((int) System.nanoTime(), saved[0], saved[1]);

        AudioAttributes audio = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
        sounds = new SoundPool.Builder().setMaxStreams(8).setAudioAttributes(audio).build();
        for (int i = 0; i < SFX.length; i++) {
            try (AssetFileDescriptor fd = assets.openFd("sfx/" + SFX[i] + ".wav")) {
                samples[i] = sounds.load(fd, 1);
            } catch (IOException error) {
                Log.w("BEASTCORE", "Could not load " + SFX[i], error);
            }
        }
    }

    private void attach(int program, int type, String name) throws IOException {
        StringBuilder source = new StringBuilder("#version 300 es\nprecision highp float;\nprecision highp int;\n");
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(assets.open("shaders/" + name), "UTF-8"))) {
            String line;
            while ((line = reader.readLine()) != null) source.append(line).append('\n');
        }
        int shader = glCreateShader(type);
        glShaderSource(shader, source.toString());
        glCompileShader(shader);
        int[] status = new int[1];
        glGetShaderiv(shader, GL_COMPILE_STATUS, status, 0);
        if (status[0] == 0) throw new IOException(glGetShaderInfoLog(shader));
        glAttachShader(program, shader);
        glDeleteShader(shader);
    }

    private int[] loadTextures() throws IOException {
        int[] textures = new int[ART.length];
        glGenTextures(textures.length, textures, 0);
        BitmapFactory.Options options = new BitmapFactory.Options();
        // The atlas uses straight alpha, just like the desktop renderer.
        options.inPremultiplied = false;
        options.inScaled = false;
        options.inPreferredConfig = Bitmap.Config.ARGB_8888;
        for (int i = 0; i < ART.length; i++) {
            try (InputStream stream = assets.open("art/" + ART[i])) {
                Bitmap image = BitmapFactory.decodeStream(stream, null, options);
                if (image == null) throw new IOException(ART[i]);
                glBindTexture(GL_TEXTURE_2D, textures[i]);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
                GLUtils.texImage2D(GL_TEXTURE_2D, 0, image, 0);
                image.recycle();
                glGenerateMipmap(GL_TEXTURE_2D);
            }
        }
        return textures;
    }

    @Override public void onSurfaceCreated(GL10 unused, EGLConfig config) {
        ready = false;
        try {
            int program = glCreateProgram();
            attach(program, GL_VERTEX_SHADER, "game.vert");
            attach(program, GL_FRAGMENT_SHADER, "game.frag");
            glLinkProgram(program);
            int[] status = new int[1];
            glGetProgramiv(program, GL_LINK_STATUS, status, 0);
            if (status[0] == 0) throw new IOException(glGetProgramInfoLog(program));
            configure(program, loadTextures());
            int error = glGetError();
            if (error != GL_NO_ERROR) throw new IOException("GL error: " + error);
            ready = true;
        } catch (IOException | RuntimeException error) {
            Log.e("BEASTCORE", "Could not load the arena", error);
            activity.runOnUiThread(activity::graphicsError);
        }
    }

    @Override public void onSurfaceChanged(GL10 unused, int w, int h) {
        width = w;
        height = h;
        lastFrame = 0;
    }

    @Override public void onDrawFrame(GL10 unused) {
        if (!ready || width <= 0 || height <= 0) return;
        long now = System.nanoTime();
        float dt = lastFrame == 0 ? 0 : (now - lastFrame) * 1e-9f;
        lastFrame = now;
        int previous = saved[0], wins = saved[1];
        int mask = render(dt, width, height, saved);
        for (int i = 0; i < samples.length; i++) {
            if ((mask & (1 << i)) != 0) sounds.play(samples[i], 1, 1, 1, 0, 1);
        }
        if (previous != saved[0] || wins != saved[1]) {
            prefs.edit().putInt("prefs", saved[0]).putInt("wins", saved[1]).apply();
        }
    }

    void pause() {
        key(0);
        lastFrame = 0;
        sounds.autoPause();
    }

    void release() {
        sounds.release();
    }
}

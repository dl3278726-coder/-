package io.beastcore.arena;

import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.graphics.Insets;
import android.opengl.GLSurfaceView;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

public final class ArenaActivity extends Activity {
    private GLSurfaceView surface;
    private GameRenderer renderer;
    private boolean fullscreen = true;
    private int finger = -1;

    @SuppressWarnings("deprecation") // setDecorFitsSystemWindows on Android 11–14
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        ActivityManager manager = getSystemService(ActivityManager.class);
        if (manager.getDeviceConfigurationInfo().reqGlEsVersion < 0x30000) {
            graphicsError();
            return;
        }
        renderer = new GameRenderer(this);
        surface = new GLSurfaceView(this);
        surface.setEGLContextClientVersion(3);
        surface.setPreserveEGLContextOnPause(true);
        surface.setKeepScreenOn(true);
        surface.setRenderer(renderer);
        surface.setOnTouchListener(this::touch);

        // In edge-to-edge mode keep the controls clear of notches. The GL view
        // and touch coordinates must use the same inner rectangle on rotation.
        FrameLayout content = new FrameLayout(this);
        content.addView(surface);
        if (Build.VERSION.SDK_INT >= 30) {
            if (Build.VERSION.SDK_INT < 35) getWindow().setDecorFitsSystemWindows(false);
            content.setOnApplyWindowInsetsListener((view, insets) -> {
                int sides = WindowInsets.Type.displayCutout();
                if (!fullscreen) sides |= WindowInsets.Type.systemBars();
                Insets safe = insets.getInsets(sides);
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
                return insets;
            });
        }
        setContentView(content);
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        }
        applyFullscreen();
    }

    void graphicsError() {
        if (isFinishing() || isDestroyed()) return;
        new AlertDialog.Builder(this).setTitle("BEASTCORE")
                .setMessage("Не удалось загрузить арену. Для игры нужен OpenGL ES 3.0 или новее.")
                .setPositiveButton("Закрыть", (dialog, which) -> finish()).setCancelable(false).show();
    }

    @SuppressWarnings("deprecation")
    private void applyFullscreen() {
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController bars = getWindow().getInsetsController();
            if (bars != null) {
                bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if (fullscreen) bars.hide(WindowInsets.Type.systemBars());
                else bars.show(WindowInsets.Type.systemBars());
            }
            getWindow().getDecorView().requestApplyInsets();
        } else {
            getWindow().getDecorView().setSystemUiVisibility(fullscreen
                    ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                      | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    : View.SYSTEM_UI_FLAG_VISIBLE);
        }
        boolean current = fullscreen;
        surface.queueEvent(() -> GameRenderer.windowState(current));
    }

    // The GL thread owns game state. Only OS operations return to the UI thread.
    private void command(int action) {
        if (action == -1) runOnUiThread(this::finish);
        if (action == 1) runOnUiThread(() -> {
            fullscreen = !fullscreen;
            applyFullscreen();
        });
    }

    private boolean touch(View view, MotionEvent motion) {
        int index = motion.getActionIndex();
        int event;
        switch (motion.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                finger = motion.getPointerId(index);
                event = 1;
                break;
            case MotionEvent.ACTION_MOVE:
                index = motion.findPointerIndex(finger);
                if (index < 0) return true;
                event = 0;
                break;
            case MotionEvent.ACTION_POINTER_UP:
            case MotionEvent.ACTION_UP:
                if (motion.getPointerId(index) != finger) return true;
                finger = -1;
                event = 2;
                break;
            case MotionEvent.ACTION_CANCEL:
                finger = -1;
                surface.queueEvent(() -> GameRenderer.pointer(3, -1, -1));
                return true;
            default:
                return true;
        }
        float x = motion.getX(index) / Math.max(1, view.getWidth());
        float y = motion.getY(index) / Math.max(1, view.getHeight());
        surface.queueEvent(() -> command(GameRenderer.pointer(event, x, y)));
        return true;
    }

    private void back() {
        if (surface == null) finish();
        else surface.queueEvent(() -> command(GameRenderer.key(27)));
    }

    @Override public void onBackPressed() {
        back();
    }

    @Override public boolean onKeyDown(int code, KeyEvent event) {
        if (surface == null) return super.onKeyDown(code, event);
        int button;
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_LEFT: button = 37; break;
            case KeyEvent.KEYCODE_DPAD_RIGHT: button = 39; break;
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_SPACE: button = 32; break;
            case KeyEvent.KEYCODE_ESCAPE: button = 27; break;
            default:
                if (code >= KeyEvent.KEYCODE_1 && code <= KeyEvent.KEYCODE_4) {
                    button = '1' + code - KeyEvent.KEYCODE_1;
                } else if (code >= KeyEvent.KEYCODE_A && code <= KeyEvent.KEYCODE_Z) {
                    button = 'A' + code - KeyEvent.KEYCODE_A;
                } else return super.onKeyDown(code, event);
        }
        if (event.getRepeatCount() == 0) surface.queueEvent(() -> command(GameRenderer.key(button)));
        return true;
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (surface == null) return;
        if (focused) applyFullscreen();
        else pauseGame();
    }

    private void pauseGame() {
        finger = -1;
        surface.queueEvent(renderer::pause);
    }

    @Override protected void onPause() {
        if (surface != null) {
            pauseGame();
            surface.onPause();
        }
        super.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        if (surface != null) surface.onResume();
    }

    @Override protected void onDestroy() {
        if (renderer != null) renderer.release();
        super.onDestroy();
    }
}

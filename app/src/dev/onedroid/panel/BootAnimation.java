// SPDX-License-Identifier: GPL-3.0-or-later

package dev.onedroid.panel;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;

/** OneDroid's own O/D mark, used while the guest system is starting. */
final class BootAnimation {
    static final float INTRO = 1.5f;
    static final float WIDTH = 150, TOP = -64, BOTTOM = 64;
    private static final int CYAN = 0xFF42C8F5, WHITE = 0xFFF5F7FB;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path ring = new Path();
    private final Path letterD = new Path();

    BootAnimation() {
        ring.setFillType(Path.FillType.EVEN_ODD);
        ring.addRoundRect(-70, -64, -4, 64, 32, 32, Path.Direction.CW);
        ring.addRoundRect(-52, -46, -22, 46, 15, 15, Path.Direction.CCW);
        letterD.moveTo(-4, -64);
        letterD.lineTo(22, -64);
        letterD.cubicTo(62, -64, 76, -42, 76, 0);
        letterD.cubicTo(76, 42, 62, 64, 22, 64);
        letterD.lineTo(-4, 64);
        letterD.lineTo(-4, 42);
        letterD.lineTo(22, 42);
        letterD.cubicTo(48, 42, 54, 25, 54, 0);
        letterD.cubicTo(54, -25, 48, -42, 22, -42);
        letterD.lineTo(-4, -42);
        letterD.close();
    }

    void draw(Canvas canvas, float cx, float cy, float unit, float seconds) {
        float pulse = 1.0f + 0.025f * (float) Math.sin(Math.max(0, seconds) * Math.PI * 1.4);
        canvas.save();
        canvas.translate(cx, cy);
        canvas.scale(unit * pulse, unit * pulse);
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(CYAN);
        paint.setAlpha(255);
        canvas.drawPath(ring, paint);
        paint.setColor(WHITE);
        canvas.drawPath(letterD, paint);
        canvas.restore();
    }
}

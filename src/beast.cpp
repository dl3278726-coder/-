#include "mesh.hpp"

namespace core {
namespace {
using namespace mesh;

// The models share an articulated chassis. Local X is the nose direction, Y
// is up and +Z points out of the flank. Reflection builds the opposite side.
Frame mirrored(Frame f, float side) {
    f.z = f.z * side;
    return f;
}
void cone(Frame f, V3 a, V3 b, float r, float end, Color c, int n = 9) {
    float s = length(f.x);
    taper(f.at(a), f.at(b), r * s, end * s, c, n);
}
void lamp(Frame f, float r, Color light, Color edge) {
    constexpr int segments = 20;
    V3 prev = f.at(X * r);
    for (int i = 1; i <= segments; i++) {
        float theta = tau * i / segments;
        V3 pt = f.at({cosf(theta) * r, sinf(theta) * r, 0});
        draw.tri(flat(f.origin, light), flat(prev, edge), flat(pt, edge));
        prev = pt;
    }
}
void blade(Frame f, V3 base, V3 elbow, V3 tip, float radius, Color tint) {
    cone(f, base, elbow, radius, radius * .67f, tint);
    cone(f, elbow, tip, radius * .67f, 0, tint);
}

struct Mech {
    enum Kind { Dragon, Wolf, Rhino, Tiger };
    Frame root, chest;
    Palette color;
    int kind;
    float open, time, lunge, guard, breathe;

    void build() const {
        tail();
        body();
        for (float s = -1; s <= 1; s += 2) {
            leg(s, true);
            leg(s, false);
            if (kind == Dragon) wing(s);
        }
        neck();
    }

    void body() const {
        bool tank = kind == Rhino;
        auto f = chest;
        oval(f, {1.10f, .57f, .56f}, carbon, 14, 9);
        plate(f,
              {{-1.04f, .12f},
               {-.72f, .51f},
               {.36f, .67f},
               {.98f, .39f},
               {1.11f, -.04f},
               {.7f, -.58f},
               {-.61f, -.43f}},
              .47f, color.dark);
        for (int i = 0; i < 4; i++) {
            auto core = chest.shift({-.51f + i * .245f, -.03f, 0}).rotZ(.12f);
            oval(core, {.32f, .539f, .58f}, i % 2 ? steel : carbon, 10, 7);
        }
        for (float s = -1; s <= 1; s += 2) {
            auto side = mirrored(chest, s).shift({-.18f, .006f, .53f});
            for (int i = 0; i < 3; i++) {
                Frame rib = side.shift({.25f * (i - 1), .014f * i, .012f * i});
                plate(rib,
                      {{-.29f, .34f}, {-.08f, .48f}, {.23f, .34f}, {.21f, -.21f}, {.04f, -.33f}, {-.13f, .09f}},
                      .072f, i == 1 ? color.dark : color.base);
            }
        }
        oval(f.shift({.62f, -.10f, 0}), {.53f, .59f, .57f}, color.base);
        cone(f, {.96f, -.15f, 0}, {1.15f, -.15f, 0}, .28f, .23f, carbon, 14);
        cone(f, {1.10f, -.15f, 0}, {1.17f, -.15f, 0}, .20f, .177f, color.trim, 14);
        lamp(f.shift({1.18f, -.15f, 0}).rotY(pi / 2), .143f, color.light, color.glow);
        if (tank) {
            auto armor = f.shift({-.10f, .39f, 0});
            oval(armor, {1.19f, .82f, .74f}, color.dark, 18, 12);
            oval(armor.shift({.025f, .103f, 0}), {1.14f, .83f, .765f}, color.base, 18, 12);
            for (int i = 0; i < 4; i++) {
                float x = .64f - .45f * i, y = .78f - .30f * x * x;
                cone(armor, {x, y, 0}, {x - .25f, y + .57f * open, 0}, .193f, 0,
                     i == 0 ? color.trim : color.dark);
                for (float s = -1; s <= 1; s += 2)
                    cone(armor, {x, y - .23f, .47f * s}, {x - .22f, y + .22f * open, .84f * s}, .145f, 0,
                         color.base);
            }
        } else {
            for (int i = 0; i < 4; i++) {
                auto back = chest.shift({-.85f + i * .36f, .35f, 0});
                oval(back, {.45f, .32f, .49f}, color.base);
                if (kind == Tiger) {
                    oval(back.shift({-.05f, .022f, 0}), {.085f, .341f, .51f}, color.dark);
                    if (i < 3) {
                        Frame spike = back.rotZ(.44f * (1 - open));
                        plate(spike,
                              {{-.15f, .24f},
                               {-.76f, 1.06f},
                               {-.35f, .94f},
                               {-.64f, 1.58f},
                               {.03f, .77f},
                               {-.25f, .79f},
                               {.12f, .24f}},
                              .066f, i % 2 ? color.trim : color.base, .12f);
                    }
                } else {
                    cone(back, {0, .15f, 0}, {-.37f, .63f, 0}, .147f, 0,
                         kind == Wolf ? color.trim : color.dark);
                }
            }
        }
    }

    void hub(Frame f, float radius, bool shoulder) const {
        f = f.scale(radius);
        oval(f, {1.f, 1.04f, .94f}, carbon, 14, 9);
        oval(f.shift({-.025f, .092f, .028f}), {1.034f, 1.06f, .96f}, color.base, 16, 10);
        cone(f, {0, 0, .53f}, {0, 0, .84f}, .87f, .795f, shoulder ? color.trim : color.dark, 20);
        cone(f, {0, 0, .80f}, {0, 0, .905f}, .778f, .69f, carbon, 20);
        cone(f, {0, 0, .89f}, {0, 0, .971f}, .66f, .55f, shoulder ? color.base : steel, 20);
        cone(f, {0, 0, .969f}, {0, 0, 1.012f}, .491f, .44f, joint, 20);
        lamp(f.shift({0, 0, 1.019f}), .35f, shoulder ? white : color.dark, shoulder ? color.glow : steel);
        if (shoulder) {
            plate(f.shift({0, 0, .11f}),
                  {{-.94f, .6f},
                   {-.59f, 1.1f},
                   {.26f, 1.21f},
                   {.84f, .81f},
                   {.96f, .46f},
                   {.41f, .76f},
                   {-.48f, .74f}},
                  .55f, color.base);
        }
    }

    void leg(float side, bool front) const {
        bool near = dot(camera.eye - root.origin, root.z) * side > 0;
        Frame lf = mirrored(root, side);
        bool tank = kind == Rhino;
        float size = tank ? 1.23f : 1;
        float wide = tank ? .07f : 0;
        V3 shoulder{front ? .53f : -.74f, 1.27f + breathe, .49f + wide};
        if (tank) shoulder.y -= .09f;
        shoulder.x += lunge * .115f - guard * .067f;
        // Each knee swings away from the folded core before the foot settles.
        V3 elbow = front ? V3{.46f, .86f, .65f + wide} : V3{-.59f, .76f, .64f + wide};
        elbow.x += (near ? -.15f : .17f);
        V3 ankle = front ? V3{.93f, .26f, .71f + wide} : V3{-1.0f, .27f, .68f + wide};
        ankle.x += (near ? -.145f : .17f);
        if (front) {
            ankle.y += lunge * (near ? .52f : .14f);
            ankle.x += lunge * (near ? .47f : 0);
            elbow.y += lunge * .24f;
        }
        V3 folded{.06f, 1.14f, .26f};
        elbow = mix(folded, elbow, open);
        ankle = mix(folded, ankle, open);
        shoulder = mix(folded, shoulder, open);
        cone(lf, shoulder, elbow, .218f * size, .18f * size, steel);
        oval(lf.shift(elbow), {.233f * size, .238f * size, .25f * size}, carbon);
        V3 delta = ankle - elbow;
        float len = length(delta);
        Frame shin = lf.shift(elbow)
                         .rotY(-atan2f(delta.z, delta.x))
                         .rotZ(atan2f(delta.y, sqrtf(delta.x * delta.x + delta.z * delta.z)));
        // The shin is a dark piston inside a flared, two-tone gauntlet.
        cone(lf, elbow, ankle, .17f * size, .179f * size, carbon);
        auto limb = shin;
        limb.y = limb.y * size;
        limb.z = limb.z * size;
        plate(limb,
              {{-.02f, -.19f},
               {.48f * len, -.22f},
               {len, -.13f},
               {len, .16f},
               {.23f * len, .285f},
               {-.082f, .12f}},
              .21f, color.base, .26f);
        cone(limb, {len * .74f, 0, 0}, {len * .89f, 0, 0}, .213f * size, .228f * size, color.dark, 10);
        plate(limb.shift({0, 0, .228f}), {{.08f, 0}, {.15f, .072f}, {len * .79f, .03f}, {len * .62f, -.039f}},
              .02f, color.trim);
        Frame paw = lf.shift(ankle).scale(size);
        oval(paw.shift({.105f, -.082f, 0}), {.381f, .163f, .287f}, carbon);
        oval(paw.shift({.1f, .003f, 0}), {.34f, .18f, .30f}, color.base, 12, 7);
        for (int j = -1; j <= 1; j++) {
            float length = tank ? .465f : (j == 0 ? .68f : .585f);
            V3 toe = {.295f, -.113f, j * .168f};
            oval(paw.shift(toe), {.152f, .133f, .108f}, color.dark, 8, 5);
            cone(paw, toe, {length, -.244f, j * .215f}, .116f, tank ? .058f : 0, tank ? silver : ivory);
        }
        hub(lf.shift(shoulder), size * (front ? .49f : .426f), front);
    }

    void tail() const {
        Frame f = chest.shift({-.86f, .035f, 0}).rotY(.11f * sinf(time * 1.98f)).rotZ((1 - open) * .74f);
        float wag = .17f * sinf(2.8f * time) + lunge * .39f;
        if (kind == Rhino) {
            cone(f, {0, .12f, 0}, {-.51f, -.24f, 0}, .193f, .06f, color.dark);
            return;
        }
        if (kind == Wolf) {
            auto t = f.rotZ(-.087f + wag * .64f);
            plate(t,
                  {{0, .23f},
                   {-.87f, .002f},
                   {-1.29f, .173f},
                   {-1.74f, 1.35f},
                   {-1.81f, .47f},
                   {-1.64f, -.37f},
                   {-1.29f, -.59f},
                   {-.55f, -.49f},
                   {0, -.13f}},
                  .28f, color.base);
            for (float s = -1; s <= 1; s += 2) {
                auto g = mirrored(t, s).shift({0, 0, .22f});
                for (int i = 0; i < 3; i++) {
                    Frame spike = g.shift({-.158f * i, .162f * i, 0});
                    plate(spike, {{-.51f, -.33f}, {-1.34f, -.37f}, {-1.86f, .48f}, {-1.12f, -.052f}}, .13f,
                          (i == 1) ? color.base : color.trim);
                }
            }
            plate(t, {{-1.37f, .33f}, {-1.78f, 1.54f}, {-1.856f, .53f}, {-1.61f, .087f}}, .245f, color.trim);
            return;
        }
        bool dragon = kind == Dragon;
        V3 prev{};
        constexpr int count = 12;
        for (int i = 1; i <= count; i++) {
            float t = i / float(count), a = t * 2.48f;
            float y = dragon ? -.63f * sinf(pi * t) + t * t * (.67f + wag)
                             : -.85f * sinf(pi * t) + t * t * (1.36f + wag);
            V3 p{-(dragon ? 1.217f : 1.074f) * (1 - cosf(a)) - .49f * sinf(2 * a), y, .29f * sinf(a * 2)};
            float r = dragon ? lerp(.26f, .065f, t) : .089f;
            cone(f, prev, p, 1.15f * r, r * .91f, carbon);
            cone(f, mix(prev, p, .085f), mix(prev, p, .91f), 1.24f * r, r,
                 dragon ? color.base : (i % 2 ? color.base : color.dark));
            if (dragon && i % 2 == 0) cone(f, prev, prev + V3{-.23f, .27f, 0}, .076f, 0, color.trim);
            prev = p;
        }
        auto tip = f.shift(prev);
        if (dragon) {
            plate(tip, {{-.18f, .20f}, {-.071f, .57f}, {.154f, .72f}, {.117f, .15f}, {0, -.13f}}, .123f,
                  color.base);
            blade(tip, {0, .28f, 0}, {.033f, .64f, 0}, {.26f, .853f, 0}, .094f, color.trim);
        } else {
            plate(tip, {{0, -.17f}, {.35f, .37f}, {.17f, .31f}, {.45f, .77f}, {-.15f, .20f}, {.036f, .22f}},
                  .083f, color.trim);
        }
    }

    void wing(float side) const {
        bool front = dot(camera.eye - chest.origin, chest.z) * side > 0;
        float flap = .085f * cosf(time * 2.45f);
        Frame f = mirrored(chest, side).shift({-.24f, .42f, .28f});
        f = f.rotY((front ? .54f : .45f) + flap)
                .rotZ((1 - open) * .87f + (front ? .028f : -.17f) + lunge * .23f);
        f = f.scale(front ? 1.f : .96f);
        // Three overlapping flight blades hinged to a swept spar.
        plate(f, {{0, .06f}, {-.43f, .94f}, {-.91f, 1.28f}, {-1.14f, .84f}, {-.62f, .30f}}, .136f, carbon);
        plate(f.shift({0, 0, .036f}),
              {{.08f, 0}, {-.37f, .92f}, {-.74f, 1.24f}, {-.79f, .82f}, {-.49f, .28f}, {-.09f, -.082f}}, .167f,
              color.base);
        plate(f,
              {{-.74f, .79f}, {-.93f, 1.26f}, {-1.58f, 1.30f}, {-1.96f, .63f}, {-1.39f, .44f}, {-.85f, .075f}},
              .072f, color.dark);
        auto edge = f.shift({0, 0, .054f});
        plate(
            edge,
            {{-.47f, .91f}, {-.76f, 1.48f}, {-1.33f, 1.90f}, {-2.26f, 2.16f}, {-1.63f, 1.48f}, {-1.01f, 1.11f}},
            .139f, color.base, .17f);
        plate(edge.shift({0, 0, .135f}), {{-.94f, 1.53f}, {-1.44f, 1.92f}, {-2.228f, 2.13f}, {-1.51f, 1.76f}},
              .047f, color.trim);
        plate(edge, {{-.65f, .8f}, {-1.18f, 1.21f}, {-2.53f, 1.56f}, {-1.95f, 1.01f}, {-1.32f, .81f}}, .135f,
              color.base, .2f);
        plate(edge.shift({0, 0, .12f}), {{-1.19f, 1.14f}, {-2.435f, 1.53f}, {-1.414f, 1.16f}}, .026f, ivory);
        plate(edge,
              {{-.76f, .61f}, {-1.39f, .83f}, {-2.31f, .764f}, {-1.79f, .477f}, {-1.19f, .373f}, {-.91f, .21f}},
              .115f, color.base);
        hub(edge.shift({-.708f, .925f, .15f}), .202f, false);
    }

    void neck() const {
        float rise = kind == Dragon ? 1.094f : kind == Rhino ? .32f : kind == Wolf ? .94f : .838f;
        rise += breathe * .52f - lunge * .18f - guard * .33f;
        V3 neck{.52f, .12f, 0};
        V3 skull = mix(neck, {.958f + lunge * .19f - guard * .2f, rise, 0}, open);
        cone(chest, neck, skull, .475f, .324f, steel);
        for (int i = 0; i < 4; i++) {
            float t = i * .211f;
            cone(chest, mix(neck, skull, t), mix(neck, skull, t + .183f), .50f - .1f * t, .45f - .07f * t,
                 i % 2 ? carbon : steel, 11);
        }
        for (float s = -1; s <= 1; s += 2) {
            auto f = mirrored(chest, s);
            for (int i = 0; i < 3; i++) {
                Frame collar = f.shift(mix(neck, skull, i * .23f + .3f) + Z * .22f);
                plate(collar, {{-.53f, .21f}, {-.34f, .33f}, {.09f, .19f}, {.18f, -.22f}, {-.21f, -.12f}},
                      .165f, kind == Wolf ? color.trim : color.base);
            }
        }
        Frame head = chest.shift(skull).rotZ(.047f * sinf(time * 2) - .20f * lunge + .32f * (1 - open));
        if (kind == Rhino)
            rhinoHead(head.scale(1.17f));
        else
            headUnit(head.scale(kind == Tiger ? 1.08f : 1));
    }

    void eye(Frame f) const {
        // Insets in the helmet with a bright slit underneath the brow.
        V3 a = f.at({.018f, .357f, 0}), b = f.at({.42f, .022f, .028f});
        V3 c = f.at({.661f, .088f, .005f}), d = f.at({.57f, .183f, 0});
        panel(a, b, c, d, joint);
        Color light = kind == Wolf ? iceBlue : kind == Rhino ? rgb(0xf4ff4c) : rgb(0xffbc12);
        a = f.at({.167f, .279f, .018f});
        b = f.at({.419f, .073f, .055f});
        c = f.at({.566f, .093f, .033f});
        d = f.at({.517f, .162f, .022f});
        draw.quad(flat(a, light), flat(b, light), flat(c, white), flat(d, light));
        lamp(f.shift({.44f, .142f, .069f}), .041f, white, white);
    }
    static constexpr Color iceBlue = rgb(0x32ffff);

    void rhinoHead(Frame f) const {
        f = f.rotZ(-.23f);
        oval(f.shift({.22f, .04f, 0}), {.65f, .58f, .535f}, color.base, 14, 9);
        plate(f, {{.094f, .061f}, {.623f, .12f}, {1.04f, -.061f}, {1.09f, -.34f}, {.88f, -.56f}, {.23f, -.46f}},
              .386f, color.base);
        plate(f.shift({.26f, .07f, 0}),
              {{-.41f, .53f}, {.166f, .51f}, {.31f, .28f}, {.18f, .20f}, {-.26f, .30f}}, .414f, color.dark);
        blade(f, {.819f, -.027f, 0}, {1.12f, .463f, 0}, {1.276f, 1.18f, 0}, .234f, color.trim);
        cone(f, {.56f, .187f, 0}, {.70f, .828f, 0}, .145f, 0, ivory);
        for (float s = -1; s <= 1; s += 2) {
            Frame ear = mirrored(f, s);
            cone(ear, {-.18f, .32f, .31f}, {-.45f, .78f, .38f}, .16f, 0, color.dark);
            plate(ear.shift({0, 0, .453f}),
                  {{-.18f, .40f}, {.16f, .413f}, {.536f, .24f}, {.24f, .134f}, {.05f, -.172f}, {-.267f, -.11f}},
                  .113f, color.base);
            eye(ear.shift({-.016f, -.03f, .558f}));
            auto lip = ear.shift({.54f, -.275f, .443f});
            plate(lip, {{0, .065f}, {.082f, .123f}, {.436f, -.061f}, {.097f, -.09f}}, .021f, carbon);
            for (int i = 0; i < 3; i++)
                cone(lip, {.1f + i * .066f, .048f - .021f * i, .024f}, {.1f + i * .066f, -.059f, .03f}, .046f,
                     0, ivory, 6);
            oval(ear.shift({.946f, -.16f, .377f}), {.066f, .063f, .026f}, carbon, 7, 5);
        }
    }

    void headUnit(Frame f) const {
        bool tiger = kind == Tiger, wolf = kind == Wolf;
        float muzzle = tiger ? .834f : 1.047f;
        oval(f.shift({.09f, .119f, 0}), {.516f, .496f, .404f}, color.dark, 13, 9);
        plate(f,
              {{-.41f, .023f},
               {-.32f, .361f},
               {.142f, .603f},
               {.49f, .396f},
               {.782f, -.086f},
               {.23f, -.151f},
               {-.175f, -.199f}},
              .366f, color.base);
        // Lower jaw and two rows of independent teeth. The hinge snaps on impact.
        Frame jaw = f.shift({.167f, -.063f, 0}).rotZ(-.448f - .101f * sinf(time * 2.83f) + lunge * .27f);
        auto chin = jaw;
        chin.x = chin.x * muzzle;
        plate(chin, {{0, .018f}, {.827f, .012f}, {.664f, -.214f}, {.092f, -.227f}}, .246f,
              wolf ? color.trim : color.base);
        plate(chin, {{.032f, .044f}, {.79f, .034f}, {.59f, -.043f}, {.027f, -.06f}}, .212f, rgb(0x381630));
        cone(f, {.24f, -.146f, 0}, {.363f, -.253f, 0}, .18f, .158f, joint);
        for (float s = -1; s <= 1; s += 2) {
            for (int i = 0; i < 5; i++) {
                float x = .438f + i * .122f;
                cone(f, {x * muzzle, -.081f, .147f * s}, {(x - .041f) * muzzle, -.22f, .161f * s}, .048f, 0,
                     ivory, 6);
                if (i < 4)
                    cone(chin, {.30f + i * .133f, .017f, .191f * s}, {.28f + i * .133f, .121f, .197f * s},
                         .043f, 0, ivory, 6);
            }
            if (tiger)
                blade(f, {.71f, -.04f, .223f * s}, {.66f, -.48f, .249f * s}, {.51f, -.917f, .223f * s}, .105f,
                      ivory);
            else
                cone(f, {.879f, -.095f, .185f * s}, {.787f, wolf ? -.389f : -.328f, .197f * s}, .072f, 0,
                     ivory);
        }
        auto nose = f;
        nose.x = nose.x * muzzle;
        plate(nose,
              {{.28f, .101f},
               {.44f, .284f},
               {.93f, .109f},
               {1.045f, .033f},
               {.995f, -.135f},
               {.66f, -.099f},
               {.412f, -.056f}},
              .244f, wolf ? color.trim : color.base);
        if (wolf || tiger)
            oval(nose.shift({.99f, .044f, 0}), {.133f, .116f, .20f}, joint);
        else {
            plate(f, {{.36f, .36f}, {.66f, .25f}, {1.01f, .076f}, {.59f, .106f}}, .137f, color.trim);
            cone(f, {.14f, .436f, 0}, {-.135f, .956f, 0}, .163f, 0, color.base);
        }
        for (float s = -1; s <= 1; s += 2) {
            Frame side = mirrored(f, s);
            Frame flank = side.shift({0, 0, .361f});
            if (kind == Dragon) {
                blade(side, {-.078f, .394f, .228f}, {-.48f, .777f, .344f}, {-.85f, 1.188f, .384f}, .164f,
                      color.trim);
                cone(side, {-.08f, .366f, .23f}, {-.205f, .517f, .285f}, .188f, .169f, color.dark);
                blade(side, {-.184f, .124f, .201f}, {-.627f, .408f, .374f}, {-.971f, .739f, .476f}, .117f,
                      ivory);
            } else {
                Frame ear = side.shift({-.26f, .26f, .178f}).scale(wolf ? 1.05f : .75f);
                plate(ear, {{-.154f, 0}, {-.253f, .744f}, {.244f, .109f}, {.15f, -.091f}}, .146f, color.base);
                plate(ear.shift({0, 0, .154f}), {{-.084f, .104f}, {-.196f, .552f}, {.101f, .169f}}, .02f,
                      carbon);
            }
            if (wolf) {
                for (int j = 0; j < 4; j++) {
                    Frame mane = side.shift({-.16f, .24f - j * .151f, .26f}).rotZ(.12f * j);
                    float tip = -1.18f - .106f * sinf(j * 1.27f);
                    plate(mane, {{0, .09f}, {-.396f, .403f}, {tip, .72f}, {-.692f, .164f}, {-.12f, -.219f}},
                          .195f, j == 1 ? color.base : color.trim);
                }
            } else if (tiger) {
                for (int j = 0; j < 3; j++) {
                    Frame stripe = flank.shift({-.143f + .151f * j, .095f + .029f * j, .09f});
                    plate(stripe, {{-.039f, .402f}, {.15f, .309f}, {.039f, .032f}, {0, .244f}}, .047f,
                          color.dark);
                }
            }
            plate(flank.shift({0, 0, .042f}),
                  {{-.718f, .346f},
                   {-.163f, .208f},
                   {.209f, .197f},
                   {.27f, .038f},
                   {-.007f, -.143f},
                   {-.462f, -.086f}},
                  .092f, wolf ? color.trim : color.base);
            plate(flank.shift({-.026f, -.127f, .022f}),
                  {{-.62f, .006f}, {-.184f, .055f}, {.18f, .043f}, {-.069f, -.11f}}, .094f, color.dark);
            plate(flank, {{-.221f, .538f}, {.223f, .412f}, {.669f, .144f}, {.403f, .16f}, {.028f, .328f}},
                  .099f, color.base);
            eye(flank.shift({.008f, 0, .131f}));
        }
    }
};
} // namespace

void drawBeast(Frame root, int index, float unfold, float time, float strike, float block, float flash) {
    auto p = colors[index];
    if (flash > 0) {
        p.base = blend(p.base, white, flash * .87f);
        p.dark = blend(p.dark, white, flash * .72f);
    }
    float breath = .039f * sinf(time * 2.81f);
    Frame chest = root.shift({strike * .11f, (index == 2 ? 1.21f : 1.32f) + breath - block * .14f, 0})
                      .rotZ(-strike * .075f + breath * .45f);
    Mech{root, chest, p, index, unfold, time, strike, block, breath}.build();
}
} // namespace core

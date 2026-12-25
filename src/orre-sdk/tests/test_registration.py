"""Exercise the actual C host with an independent game, without any game images."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class RegisteredGame(unittest.TestCase):
    def test_lifecycle(self):
        sdk = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("orre_game.h", "orre_runtime.c"):
                shutil.copyfile(sdk / name, folder / name)
            (folder / "orre_identity.h").write_text('#define ORRE_GAME_ID "second-game"\n')
            (folder / "test.c").write_text(r"""
#include "orre_runtime.c"
#include <assert.h>
#include <stdio.h>
void colo_log(const char *s, ...) {(void)s;}
void colo_fatal(const char *s, ...) {(void)s; abort();}
static int ticks, wins, leaves;
static int enter(int key, const char *door) {
    assert(!orre_enter("pier", "boot")); /* no nested transitions */
    if (key == 1) return !strcmp(door,"boot");
    return !strcmp(door, "side-door");
}
static int tick(int ready) { ticks += ready; return ready; }
static void result(uint32_t id, uint32_t code) { wins += (id == 15 && code == 2); }
static void leave(void) { ++leaves; }
static int draw(uint32_t layer, int pass) { return layer == 4 && pass == 2; }
static OrreLevel rooms[] = {{"pier",1,enter}, {"shop",3,enter}};
static OrreGame demo = {
    .api=ORRE_GAME_API, .size=sizeof(OrreGame), .id=ORRE_GAME_ID,
    .levels=rooms, .count=2, .start="pier", .field_floor=33,
    .update=tick, .leave_floor=leave, .battle_return=result, .render=draw
};
const OrreGame *orre_game(void) { return &demo; }
int main(void) {
    OrreGame other = demo;
    other.id="wrong"; assert(!register_game(&other));
    other=demo; other.api++; assert(!register_game(&other));
    other=demo; other.size--; assert(!register_game(&other));
    other=demo; other.start="missing"; assert(!register_game(&other));
    rooms[1].id="pier"; assert(!register_game(&demo)); rooms[1].id="shop";
    orre_boot();
    assert(!register_game(&demo) && orre_current()==&rooms[0]);
    assert(orre_floor(0x384)==33 && orre_owns_floor(33));
    assert(!orre_enter("shop","bad-door") && orre_current()==&rooms[0]);
    assert(orre_enter("shop","side-door") && orre_current()->key==3);
    assert(!orre_enter("missing","x") && orre_current()==&rooms[1]);
    assert(!orre_update(0) && orre_update(1) && ticks==1);
    assert(orre_render(4,2) && !orre_render(4,1));
    assert(orre_floor(4)==4 && leaves==2);
    orre_result(15,2); assert(wins==1 && orre_current()==&rooms[1]);
    return 0;
}
""")
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "test.c", "-o", "test"], cwd=folder, check=True)
            subprocess.run([folder / "test"], cwd=folder, check=True)

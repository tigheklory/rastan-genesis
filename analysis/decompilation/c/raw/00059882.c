/* ORIGINAL ARCADE PC $059882–$05988A. Exact 68000 reconstruction.
 * Called by $041F30. Each palette writer checks the shared mode itself. */
extern void arcade_59962(void);
extern void arcade_599b2(void);

void arcade_59882(void)
{
    arcade_59962();
    arcade_599b2();
}

/*
 * The 2026 Christmas demo: the C runtime starts it, the assembly does
 * the rest and never comes back (xmas.s).
 */
void xmas_main(void);

void main(void) {
    xmas_main();
}

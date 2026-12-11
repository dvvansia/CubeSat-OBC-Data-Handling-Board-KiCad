/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 Dhruv (github.com/dvvansia) */
/**
 * @file syscalls.c
 * @brief Minimal newlib system calls for a bare-metal build with no file system.
 *
 * The firmware prints through uart_printf() (vsnprintf + port_uart_write), not stdio, so these
 * only stop newlib's nosys stubs from being linked. They fail with EBADF/ENOSYS on purpose.
 * STATUS: compiles; not run on hardware.
 */
#include <errno.h>
#include <sys/types.h>

int _close(int fd)                       { (void)fd; errno = EBADF; return -1; }
off_t _lseek(int fd, off_t off, int dir) { (void)fd; (void)off; (void)dir; errno = ESPIPE; return -1; }
int _read(int fd, char *buf, int len)    { (void)fd; (void)buf; (void)len; errno = ENOSYS; return -1; }
int _write(int fd, const char *buf, int len) { (void)fd; (void)buf; (void)len; errno = ENOSYS; return -1; }

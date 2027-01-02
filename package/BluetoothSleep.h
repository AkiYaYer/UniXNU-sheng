/* SPDX-License-Identifier: BSD-2-Clause-Patent */
#ifndef SHENG_BLUETOOTH_SLEEP_H
#define SHENG_BLUETOOTH_SLEEP_H

enum { BtKeep = 0, BtKeepReply = 1, BtCold = 2, BtBusy = 4 };
/* The worker publishes snapshots; sysctl readers never touch UART registers. */
struct ShengBtSleepStats {
    uint32_t policy, last_mode, sleeps, wakes, requests, replies, sleep_replies;
    uint32_t fallbacks, wake_failures, flags, engine, owners, sleep_owners;
    uint32_t priority, drain_timeouts, ack_timeouts, park_ms;
    uint32_t last_cmd, last_evt, scan_sent, scan_done, scan_pending, scan_status;
    int32_t sleep_error, wake_error, power_error, boot_error;
};
#endif

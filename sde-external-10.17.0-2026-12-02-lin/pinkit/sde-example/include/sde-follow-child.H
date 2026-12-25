//
// Copyright (C) 2026-2026 Intel Corporation.
// SPDX-License-Identifier: MIT
//
#if !defined(_SDE_FOLLOW_CHILD_H_)
#define _SDE_FOLLOW_CHILD_H_

#include "pin.H"

// Register a follow-child callback. Policy: if any callback returns FALSE,
// the dispatcher returns FALSE (no instrumentation for the child).
// SDE's own callbacks control trace directory creation and output file naming.
void sde_register_follow_child(FOLLOW_CHILD_PROCESS_CALLBACK fun, VOID* v);

void sde_init_follow_child();

#endif

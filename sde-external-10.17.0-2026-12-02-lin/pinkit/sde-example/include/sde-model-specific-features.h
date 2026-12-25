//
// Copyright (C) 2004-2026 Intel Corporation.
// SPDX-License-Identifier: MIT
//

#if !defined(_SDE_MODEL_SPECIFIC_FEATURES_H_)
#define _SDE_MODEL_SPECIFIC_FEATURES_H_

#include "xed-interface.h"

int sde_is_sparse_operation(const xed_decoded_inst_t* xedd);
int sde_is_gather(const xed_decoded_inst_t* xedd);
int sde_is_scatter(const xed_decoded_inst_t* xedd);
int sde_is_sse(const xed_decoded_inst_t* xedd);
int sde_has_avx2_mask(xed_decoded_inst_t* xedd);
xed_reg_enum_t sde_get_avx2_mask_vector(const xed_decoded_inst_t* xedd);

#endif

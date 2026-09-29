package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/** masked: data (row-level beneficiary records) was withheld because the caller lacks data:sensitive:view. */
public record DataLogResponse(
        UUID id,
        MinimalRef project,
        MinimalRef program,
        String assetUid,
        Integer submissionCount,
        List<Map<String, Object>> data,
        boolean masked,
        AuditResponse audit) {

    public DataLogResponse withoutData() {
        return new DataLogResponse(id, project, program, assetUid, submissionCount, null, true, audit);
    }
}

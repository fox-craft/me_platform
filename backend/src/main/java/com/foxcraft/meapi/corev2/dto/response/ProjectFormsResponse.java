package com.foxcraft.meapi.corev2.dto.response;

import java.util.List;

/** A project and the forms the caller sees in it (the Forms page). */
public record ProjectFormsResponse(MinimalRef project, List<ProjectFormResponse> forms) {
}

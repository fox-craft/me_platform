package com.foxcraft.meapi.corev2.dto.response;

import java.util.List;

/**
 * A FormBuilder form the caller can edit, offered for linking to a project, with the projects
 * it is already linked to.
 */
public record KoboFormOption(
        String uid,
        String name,
        String owner,
        String deploymentStatus,
        String dateModified,
        Integer submissionCount,
        String formbuilderUrl,
        List<MinimalRef> linkedProjects) {
}

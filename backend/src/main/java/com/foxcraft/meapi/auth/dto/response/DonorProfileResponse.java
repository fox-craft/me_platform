package com.foxcraft.meapi.auth.dto.response;

public record DonorProfileResponse(
        String id,
        String name,
        String grantFocusArea,
        Double annualBudget
) implements ProfileResponse {
    @Override
    public String getId() {
        return id;
    }

    @Override
    public String getName() {
        return name;
    }
}

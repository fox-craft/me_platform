package com.foxcraft.meapi.auth.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.User;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface UserRepository extends JpaRepository<User, UUID>, JpaSpecificationExecutor<User> {
    /** Case-insensitive; users without a tenant (access requests) are found too. */
    @Query("SELECT u FROM User u LEFT JOIN FETCH u.entity WHERE lower(u.email) = lower(:s2)")
    Optional<User> findUserByEmail(String s2);

    @Query("SELECT count(u) > 0 FROM User u WHERE lower(u.email) = lower(:email)")
    boolean existsByEmail(String email);

    boolean existsByEntityId(UUID entityId);

    /** [id, firstName, lastName, email, entityId] of the active users, without loading their access. */
    @Query("SELECT u.id, u.firstName, u.lastName, u.email, e.id FROM User u LEFT JOIN u.entity e WHERE u.status = com.foxcraft.meapi.auth.domain.Status.ACTIVE")
    List<Object[]> findActiveRefs();

    /** The user who signed in with this provider account before. */
    @Query("SELECT i.user FROM UserIdentity i WHERE i.provider = :provider AND i.subject = :subject")
    Optional<User> findByIdentity(AuthProvider provider, String subject);

    /**
     * Puts users created before tenants were enforced into the root tenant. Access
     * requests (SSO sign-ins of unknown emails) stay without a tenant until an admin sets one.
     */
    @Modifying
    @Query(value = "UPDATE app_user SET entity_id = :entityId WHERE entity_id IS NULL AND status <> 'ACCESS_REQUEST'", nativeQuery = true)
    int assignTenantWhereMissing(UUID entityId);

    /** Users from before sign-in providers were tracked signed in with a password. */
    @Modifying
    @Query(value = """
            INSERT INTO app_user_identity (id, user_id, provider, linked_date, deleted)
            SELECT uuidv7(), u.id, 'PASSWORD', now(), false FROM app_user u
            WHERE NOT EXISTS (SELECT 1 FROM app_user_identity i WHERE i.user_id = u.id)
              AND u.status <> 'ACCESS_REQUEST'""", nativeQuery = true)
    int addPasswordIdentityWhereMissing();
}

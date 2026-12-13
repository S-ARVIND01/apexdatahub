/**
 * useProfiles - data fetching for the Phase 7 driver / team views.
 *
 * Loads the season driver and constructor lists once, then the selected profile
 * on demand. Same cancellation-guard pattern as the other data hooks.
 */
import { useEffect, useState } from 'react';
import { f1Api } from '../lib/api';
import type { ConstructorProfile, ConstructorSummary, DriverProfile, DriverSummary } from '../types/f1';

export interface ProfilesState {
  drivers: DriverSummary[];
  constructors: ConstructorSummary[];
  driverProfile: DriverProfile | null;
  constructorProfile: ConstructorProfile | null;
  loading: boolean;
  profileLoading: boolean;
  error: string | null;
}

export function useProfiles(
  year: number,
  driverId: string | null,
  constructorId: string | null,
): ProfilesState {
  const [drivers, setDrivers] = useState<DriverSummary[]>([]);
  const [constructors, setConstructors] = useState<ConstructorSummary[]>([]);
  const [driverProfile, setDriverProfile] = useState<DriverProfile | null>(null);
  const [constructorProfile, setConstructorProfile] = useState<ConstructorProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileLoading, setProfileLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([f1Api.getDrivers(year), f1Api.getConstructors(year)])
      .then(([driverList, teamList]) => {
        if (cancelled) return;
        setDrivers(driverList);
        setConstructors(teamList);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setDrivers([]);
        setConstructors([]);
        setError(err instanceof Error ? err.message : 'Failed to load season entities.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [year]);

  useEffect(() => {
    if (!driverId) return;
    let cancelled = false;
    f1Api
      .getDriverProfile(driverId, year)
      .then((profile) => {
        if (!cancelled) setDriverProfile(profile);
      })
      .catch(() => {
        if (!cancelled) setDriverProfile(null);
      })
      .finally(() => {
        if (!cancelled) setProfileLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [driverId, year]);

  useEffect(() => {
    if (!constructorId) return;
    let cancelled = false;
    f1Api
      .getConstructorProfile(constructorId, year)
      .then((profile) => {
        if (!cancelled) setConstructorProfile(profile);
      })
      .catch(() => {
        if (!cancelled) setConstructorProfile(null);
      })
      .finally(() => {
        if (!cancelled) setProfileLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [constructorId, year]);

  return {
    drivers,
    constructors,
    driverProfile: driverProfile?.driver.driver_id === driverId
      && driverProfile.seasons.every((season) => season.season_year === year) ? driverProfile : null,
    constructorProfile: constructorProfile?.constructor.constructor_id === constructorId
      && constructorProfile.seasons.every((season) => season.season_year === year) ? constructorProfile : null,
    loading,
    profileLoading,
    error,
  };
}

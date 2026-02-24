import { SessionPersistence, SessionResult } from './persistence';

const API_BASE_URL = 'http://10.0.2.2:8000'; // Standard Android Emulator loopback

/**
 * SyncEngine Service
 * Handles the background synchronization of locally saved biomechanical sessions
 * to the centralized cloud backend.
 */
export class SyncEngine {
  private static isSyncing = false;

  /**
   * Synchronizes all unsynced sessions to the backend.
   */
  static async syncAll() {
    if (this.isSyncing) return;
    this.isSyncing = true;

    try {
      console.log("[Sync] Intelligence Bridge initiating...");
      const localSessions = await SessionPersistence.getAllSessions();
      const unsynced = localSessions.filter(s => !s.synced);

      if (unsynced.length === 0) {
        console.log("[Sync] Ecosystem in sync.");
        this.isSyncing = false;
        return;
      }

      for (const session of unsynced) {
        await this.syncSession(session);
      }
    } catch (error) {
      console.error("[Sync] Bridge failure:", error);
    } finally {
      this.isSyncing = false;
    }
  }

  /**
   * Pushes a single session to the cloud.
   */
  private static async syncSession(session: SessionResult) {
    try {
      const response = await fetch(`${API_BASE_URL}/sync`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(session),
      });

      if (response.ok) {
        await SessionPersistence.markAsSynced(session.id);
        console.log(`[Sync] Session ${session.id} bridged successfully.`);
      } else {
        console.warn(`[Sync] Failed to bridge session ${session.id}:`, response.status);
      }
    } catch (error) {
      console.error(`[Sync] Error pushing session ${session.id}:`, error);
      throw error;
    }
  }
}

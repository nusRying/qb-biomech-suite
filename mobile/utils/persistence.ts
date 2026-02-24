import * as FileSystem from 'expo-file-system';

const STORAGE_PATH = (FileSystem as any).documentDirectory + 'sessions/';

export interface SessionResult {
  id: string;
  timestamp: string;
  grade: string;
  overallScore: number;
  report: any;
  videoUri?: string;
  synced?: boolean;
}

/**
 * SessionPersistence Service
 * Manages local storage of biomechanical analysis results using the FileSystem.
 * Optimized for true offline standalone operation.
 */
export class SessionPersistence {
  /**
   * Initializes the storage directory.
   */
  static async init() {
    const info = await FileSystem.getInfoAsync(STORAGE_PATH);
    if (!info.exists) {
      console.log("[Persistence] Creating session storage directory...");
      await FileSystem.makeDirectoryAsync(STORAGE_PATH, { intermediates: true });
    }
  }

  /**
   * Saves a new session result to local storage.
   */
  static async saveSession(session: SessionResult) {
    await this.init();
    const filePath = `${STORAGE_PATH}${session.id}.json`;
    await FileSystem.writeAsStringAsync(filePath, JSON.stringify(session));
    console.log("[Persistence] Session saved locally:", session.id);
  }

  /**
   * Retrieves all locally saved sessions.
   */
  static async getAllSessions(): Promise<SessionResult[]> {
    await this.init();
    const files = await FileSystem.readDirectoryAsync(STORAGE_PATH);
    const sessions: SessionResult[] = [];

    for (const file of files) {
      if (file.endsWith('.json')) {
        const content = await FileSystem.readAsStringAsync(`${STORAGE_PATH}${file}`);
        sessions.push(JSON.parse(content));
      }
    }

    // Sort by timestamp (newest first)
    return sessions.sort((a, b) => 
      new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
    );
  }

  /**
   * Marks a session as synced.
   */
  static async markAsSynced(id: string) {
    const sessions = await this.getAllSessions();
    const session = sessions.find(s => s.id === id);
    if (session) {
      session.synced = true;
      await this.saveSession(session);
    }
  }

  /**
   * Deletes a specific session.
   */
  static async deleteSession(id: string) {
    const filePath = `${STORAGE_PATH}${id}.json`;
    await FileSystem.deleteAsync(filePath, { idempotent: true });
  }
}

import React, { useState, useEffect } from 'react';
import { StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator, Image } from 'react-native';
import { Text, View } from '@/components/Themed';
import { BarChart3, TrendingUp, Zap, ChevronRight, BookOpen } from 'lucide-react-native';
import { SessionPersistence, SessionResult } from '@/utils/persistence';
import { DRILL_MEDIA } from '@/constants/drills';

export default function AnalysisScreen() {
  const [latestSession, setLatestSession] = useState<SessionResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadData = async () => {
      const sessions = await SessionPersistence.getAllSessions();
      if (sessions.length > 0) {
        setLatestSession(sessions[0]);
      }
      setLoading(false);
    };
    loadData();
  }, []);

  if (loading) {
    return (
      <View style={[styles.container, { justifyContent: 'center', alignItems: 'center' }]}>
        <ActivityIndicator size="large" color="#FFD700" />
        <Text style={{ marginTop: 20, color: '#888' }}>LOADING ELITE METRICS...</Text>
      </View>
    );
  }

  const recommendations = latestSession?.report?.coach_notes || [
    { metric: "Improve X-Factor", recommendation: { name: "Torque Squat Drills" } },
    { metric: "Arm Acceleration", recommendation: { name: "External Rotation ISO" } },
  ];

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ paddingBottom: 40 }}>
      <View style={styles.header}>
        <Text style={styles.title}>Deep Analysis</Text>
        <Text style={styles.subtitle}>On-Device Edge Analytics</Text>
      </View>

      {/* Top Level Stats */}
      <View style={styles.grid}>
        <View style={styles.statCard}>
          <BarChart3 color="#FFD700" size={24} />
          <Text style={styles.statVal}>{latestSession?.overallScore || '00.0'}</Text>
          <Text style={styles.statLabel}>BIOMECH SCORE</Text>
        </View>

        <View style={styles.statCard}>
          <TrendingUp color="#10b981" size={24} />
          <Text style={styles.statVal}>{latestSession?.grade || 'N/A'}</Text>
          <Text style={styles.statLabel}>PROFESSIONAL GRADE</Text>
        </View>
      </View>

      {/* Coach's Corner Section */}
      <View style={styles.sectionHeader}>
        <BookOpen color="#FFD700" size={20} />
        <Text style={styles.sectionTitle}>Coach's Corner</Text>
      </View>

      <View style={styles.coachContainer}>
        <Text style={styles.coachIntro}>
          {latestSession 
            ? `Based on your session from ${new Date(latestSession.timestamp).toLocaleDateString()}, the AI identifica these key focus areas:`
            : "Record your first session to see elite coaching insights."}
        </Text>
        
        {recommendations.map((rec: any, i: number) => {
          const media = DRILL_MEDIA[rec.recommendation.name];
          return (
            <TouchableOpacity key={i} style={styles.recItem}>
              <View style={styles.recIconWrapper}>
                {media ? (
                  <Image source={{ uri: media.thumbnail }} style={styles.recThumb} />
                ) : (
                  <Zap color="#FFD700" size={20} />
                )}
              </View>
              <View style={styles.recContent}>
                <Text style={styles.recTitle}>{rec.metric}</Text>
                <Text style={styles.recDrill}>{rec.recommendation.name}</Text>
                {media && <Text style={styles.recDesc}>{media.description}</Text>}
              </View>
              <ChevronRight color="#444" size={20} />
            </TouchableOpacity>
          );
        })}
        
        {latestSession && (
          <TouchableOpacity style={styles.fullReportBtn}>
            <Text style={styles.fullReportText}>GENERATE FULL PRO COMPARISON</Text>
          </TouchableOpacity>
        )}
      </View>

      <View style={styles.prompt}>
        <Text style={styles.promptText}>
          {latestSession?.overallScore && latestSession.overallScore > 90 
            ? "Your 3D Reconstruction stability is in the top 5% of elite performers."
            : "Consistency is key. Focus on matching the elite benchmarks in your next session."}
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0A0A0A',
    padding: 20,
  },
  header: {
    marginTop: 40,
    marginBottom: 20,
    backgroundColor: 'transparent',
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: 'white',
  },
  subtitle: {
    fontSize: 14,
    color: '#888',
    marginTop: 4,
  },
  grid: {
    flexDirection: 'row',
    gap: 15,
    marginBottom: 30,
    backgroundColor: 'transparent',
  },
  statCard: {
    flex: 1,
    backgroundColor: '#111',
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#222',
    alignItems: 'center',
  },
  statVal: {
    fontSize: 28,
    fontWeight: '900',
    color: 'white',
    marginVertical: 4,
  },
  statLabel: {
    fontSize: 8,
    color: '#666',
    letterSpacing: 1,
    fontWeight: 'bold',
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 15,
    backgroundColor: 'transparent',
  },
  sectionTitle: {
    color: 'white',
    fontSize: 18,
    fontWeight: 'bold',
    letterSpacing: 1,
  },
  coachContainer: {
    backgroundColor: '#111',
    borderRadius: 20,
    padding: 20,
    borderWidth: 1,
    borderColor: '#1A1A1A',
  },
  coachIntro: {
    color: '#888',
    fontSize: 12,
    lineHeight: 18,
    marginBottom: 20,
  },
  recItem: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1A1A1A',
    padding: 12,
    borderRadius: 12,
    marginBottom: 10,
    borderWidth: 1,
    borderColor: '#222',
  },
  recIconWrapper: {
    width: 60,
    height: 60,
    borderRadius: 8,
    backgroundColor: '#000',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 15,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#333',
  },
  recThumb: {
    width: '100%',
    height: '100%',
    resizeMode: 'cover',
  },
  recContent: {
    flex: 1,
    backgroundColor: 'transparent',
  },
  recTitle: {
    color: '#FFD700',
    fontSize: 9,
    fontWeight: 'bold',
    letterSpacing: 1,
    textTransform: 'uppercase',
  },
  recDrill: {
    color: 'white',
    fontSize: 15,
    fontWeight: 'bold',
    marginTop: 2,
  },
  recDesc: {
    color: '#666',
    fontSize: 10,
    marginTop: 4,
    lineHeight: 14,
  },
  fullReportBtn: {
    marginTop: 20,
    backgroundColor: '#FFD700',
    paddingVertical: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  fullReportText: {
    color: 'black',
    fontWeight: '900',
    fontSize: 11,
    letterSpacing: 1,
  },
  prompt: {
    marginTop: 30,
    padding: 20,
    alignItems: 'center',
    backgroundColor: 'transparent',
  },
  promptText: {
    color: '#10b981',
    textAlign: 'center',
    fontSize: 12,
    fontStyle: 'italic',
  },
});

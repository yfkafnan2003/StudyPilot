import { File } from 'expo-file-system';
import { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  ScrollView,
  TextInput,
  Pressable,
  StyleSheet,
  Modal,
  Alert,
  ActivityIndicator,
} from 'react-native';

import { apiRequest, uploadDocument } from '../../services/api';
import { Feather } from '@expo/vector-icons';

export default function SubjectsScreen({ navigation }) {
  const [subjects, setSubjects] = useState([]);
  const [search, setSearch] = useState('');
  const [selectedSubject, setSelectedSubject] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [newSubject, setNewSubject] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [generatingDocumentId, setGeneratingDocumentId] = useState(null);

  const loadSubjects = useCallback(async () => {
    try {
      const data = await apiRequest('/subjects/');

      const subjectsWithMaterials = await Promise.all(
        data.map(async (subject) => {
          const documents = await apiRequest(
            `/documents/?subject_id=${subject.id}`
          );

          return {
            ...subject,
            id: String(subject.id),
            icon: 'book-open',
            color: subject.color || '#EDE9FE',
            materials: documents.map((document) => ({
              id: String(document.id),
              title: document.title,
              type: 'PDF Document',
              icon: 'book-open',
              uri: document.file_path,
            })),
          };
        })
      );

      setSubjects(subjectsWithMaterials);
    } catch (error) {
      Alert.alert('Error', error.message || 'Unable to load subjects.');
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    loadSubjects();
  }, [loadSubjects]);

  const filteredSubjects = subjects.filter((subject) =>
    subject.name.toLowerCase().includes(search.toLowerCase())
  );

  const handleAddSubject = async () => {
    const name = newSubject.trim();

    if (!name) {
      Alert.alert('Missing name', 'Please enter a subject name.');
      return;
    }

    const alreadyExists = subjects.some(
      (subject) => subject.name.toLowerCase() === name.toLowerCase()
    );

    if (alreadyExists) {
      Alert.alert('Already exists', 'This subject has already been added.');
      return;
    }

    setSaving(true);

    try {
      const created = await apiRequest('/subjects/', {
        method: 'POST',
        body: JSON.stringify({
          name,
          description: '',
          color: '#EDE9FE',
        }),
      });

      setSubjects((previous) => [
        ...previous,
        {
          ...created,
          id: String(created.id),
          icon: 'book-open',
          color: created.color || '#EDE9FE',
          materials: [],
        },
      ]);

      setNewSubject('');
      setModalVisible(false);
      Alert.alert('Success', 'Subject added successfully.');
    } catch (error) {
      Alert.alert('Error', error.message || 'Unable to add subject.');
    } finally {
      setSaving(false);
    }
  };

  const handlePickPDF = async () => {
    try {
      const result = await File.pickFileAsync({
        mimeTypes: ['application/pdf'],
      });

      if (result.canceled) return;

      const file = result.result;

      console.log('PICKED PDF:', JSON.stringify({
        uri: file.uri,
        name: file.name,
        size: file.size,
        type: file.type,
      }));

      const uploaded = await uploadDocument(selectedSubject.id, file);

      const material = {
        id: String(uploaded.id),
        title: uploaded.title,
        type: 'PDF Document',
        icon: 'book-open',
        uri: uploaded.file_path,
      };

      const updatedSubject = {
        ...selectedSubject,
        materials: [...selectedSubject.materials, material],
      };

      setSubjects((previous) =>
        previous.map((subject) =>
          subject.id === selectedSubject.id ? updatedSubject : subject
        )
      );

      setSelectedSubject(updatedSubject);

      Alert.alert('Success', 'PDF uploaded and saved successfully.');
    } catch (error) {
      Alert.alert('Upload Error', error.message || 'Unable to upload this PDF.');
      console.error(error);
    }
  };
  const handleGenerateQuiz = async (documentId) => {
    setGeneratingDocumentId(documentId);

    try {
      const result = await apiRequest(
        `/documents/${documentId}/generate-quiz`,
        {
          method: 'POST',
          body: JSON.stringify({ question_count: 10 }),
        }
      );

      if (!result.questions || result.questions.length === 0) {
        throw new Error('The AI did not generate any questions.');
      }

      navigation.navigate('Quiz', {
        quiz: result.quiz,
        questions: result.questions,
      });
    } catch (error) {
      Alert.alert(
        'Quiz Generation Failed',
        error.message || 'Unable to generate a quiz.'
      );
    } finally {
      setGeneratingDocumentId(null);
    }
  };
  if (loading) {
    return (
      <View style={[styles.container, styles.center]}>
        <ActivityIndicator size="large" color="#2563EB" />
        <Text style={styles.loadingText}>Loading subjects...</Text>
      </View>
    );
  }

  if (selectedSubject) {
    return (
      <View style={styles.container}>
        <View style={styles.detailHeader}>
          <Pressable onPress={() => setSelectedSubject(null)}>
            <Text style={styles.backButton}>Back</Text>
          </Pressable>

          <Feather name={selectedSubject.icon} size={42} color="#2563EB" />
          <Text style={styles.title}>{selectedSubject.name}</Text>
          <Text style={styles.subtitle}>
            {selectedSubject.materials.length} study materials
          </Text>
        </View>

        <Text style={styles.sectionTitle}>Your Materials</Text>

        <Pressable style={styles.uploadButton} onPress={handlePickPDF}>
          <Text style={styles.uploadButtonText}>Select PDF Document</Text>
        </Pressable>

        {selectedSubject.materials.length === 0 ? (
          <View style={styles.emptyCard}>
            <Feather name="file-text" size={36} color="#94A3B8" />
            <Text style={styles.emptyTitle}>No materials yet</Text>
            <Text style={styles.emptyText}>
              Your notes and documents will appear here.
            </Text>
          </View>
        ) : (
          <ScrollView>
            {selectedSubject.materials.map((material) => (
              <View key={material.id} style={styles.materialCard}>
                <Feather name={material.icon} size={24} color="#2563EB" />
                <View style={styles.materialInfo}>
                  <Text style={styles.materialTitle}>{material.title}</Text>
                  <Text style={styles.materialType}>{material.type}</Text>
                  <Pressable
                    style={styles.generateQuizButton}
                    onPress={() => handleGenerateQuiz(material.id)}
                    disabled={generatingDocumentId !== null}
                  >
                    {generatingDocumentId === material.id ? (
                      <ActivityIndicator size="small" color="#FFFFFF" />
                    ) : (
                      <Text style={styles.generateQuizButtonText}>
                        Generate AI Quiz
                      </Text>
                    )}
                  </Pressable>
                </View>
              </View>
            ))}
          </ScrollView>
        )}

        <Text style={styles.note}>
          Document upload and management will be connected separately.
        </Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>My Subjects</Text>
        <Text style={styles.subtitle}>
          Organize your learning materials.
        </Text>
      </View>

      <TextInput
        style={styles.searchInput}
        placeholder="Search subjects..."
        value={search}
        onChangeText={setSearch}
      />

      <View style={styles.sectionHeader}>
        <Text style={styles.sectionTitle}>All Subjects</Text>
        <Text style={styles.count}>{subjects.length} subjects</Text>
      </View>

      <ScrollView showsVerticalScrollIndicator={false}>
        {filteredSubjects.length === 0 ? (
          <Text style={styles.emptySearch}>
            {search ? 'No subjects found.' : 'No subjects yet. Add your first subject!'}
          </Text>
        ) : (
          filteredSubjects.map((subject) => (
            <Pressable
              key={subject.id}
              style={styles.subjectCard}
              onPress={() => setSelectedSubject(subject)}
            >
              <View
                style={[
                  styles.subjectIconContainer,
                  { backgroundColor: subject.color },
                ]}
              >
                <Feather name={subject.icon} size={24} color="#2563EB" />
              </View>

              <View style={styles.subjectInfo}>
                <Text style={styles.subjectName}>{subject.name}</Text>
                <Text style={styles.materialCount}>
                  {subject.materials.length} materials
                </Text>
              </View>

              <Feather name="chevron-right" size={22} color="#94A3B8" />
            </Pressable>
          ))
        )}
      </ScrollView>

      <Pressable
        style={styles.addButton}
        onPress={() => setModalVisible(true)}
      >
        <Text style={styles.addButtonText}>+ Add Subject</Text>
      </Pressable>

      <Modal
        visible={modalVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Add New Subject</Text>

            <TextInput
              style={styles.modalInput}
              placeholder="Enter subject name"
              value={newSubject}
              onChangeText={setNewSubject}
              autoFocus
            />

            <Pressable
              style={styles.modalButton}
              onPress={handleAddSubject}
              disabled={saving}
            >
              {saving ? (
                <ActivityIndicator color="#FFFFFF" />
              ) : (
                <Text style={styles.modalButtonText}>Add Subject</Text>
              )}
            </Pressable>

            <Pressable
              onPress={() => {
                setModalVisible(false);
                setNewSubject('');
              }}
            >
              <Text style={styles.cancelButton}>Cancel</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F8FAFC',
    paddingHorizontal: 20,
    paddingTop: 55,
  },
  center: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 12,
    color: '#64748B',
  },
  header: {
    marginBottom: 22,
  },
  title: {
    fontSize: 27,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  subtitle: {
    fontSize: 14,
    color: '#64748B',
    marginTop: 6,
  },
  searchInput: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    borderRadius: 12,
    padding: 14,
    fontSize: 14,
    marginBottom: 25,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#0F172A',
    marginBottom: 15,
  },
  count: {
    color: '#64748B',
    fontSize: 12,
  },
  subjectCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 14,
    marginBottom: 13,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  subjectIconContainer: {
    width: 52,
    height: 52,
    borderRadius: 13,
    justifyContent: 'center',
    alignItems: 'center',
  },
  subjectIcon: {
    fontSize: 26,
  },
  subjectInfo: {
    flex: 1,
    marginLeft: 14,
  },
  subjectName: {
    fontSize: 15,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  materialCount: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 5,
  },
  arrow: {
    fontSize: 26,
    color: '#94A3B8',
  },
  addButton: {
    backgroundColor: '#2563EB',
    padding: 16,
    borderRadius: 13,
    alignItems: 'center',
    marginTop: 12,
    marginBottom: 15,
  },
  addButtonText: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: 'bold',
  },
  detailHeader: {
    alignItems: 'center',
    marginBottom: 35,
  },
  backButton: {
    alignSelf: 'flex-start',
    width: '100%',
    color: '#2563EB',
    fontSize: 16,
    marginBottom: 25,
  },
  detailIcon: {
    fontSize: 45,
    marginBottom: 12,
  },
  uploadButton: {
    backgroundColor: '#2563EB',
    padding: 15,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 20,
  },
  uploadButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
  },
  emptyCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    padding: 25,
    alignItems: 'center',
  },
  emptyIcon: {
    fontSize: 35,
    marginBottom: 10,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  emptyText: {
    fontSize: 13,
    color: '#64748B',
    textAlign: 'center',
    marginTop: 7,
  },
  materialCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderRadius: 13,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  materialIcon: {
    fontSize: 27,
    marginRight: 14,
  },
  materialInfo: {
    flex: 1,
  },
  materialTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#0F172A',
  },
  materialType: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 5,
  },
  generateQuizButton: {
    backgroundColor: '#2563EB',
    paddingVertical: 9,
    paddingHorizontal: 13,
    borderRadius: 8,
    alignSelf: 'flex-start',
    marginTop: 10,
  },
  generateQuizButtonText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: 'bold',
  },  note: {
    color: '#94A3B8',
    fontSize: 12,
    textAlign: 'center',
    marginVertical: 15,
  },
  emptySearch: {
    color: '#64748B',
    textAlign: 'center',
    marginTop: 30,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.5)',
    justifyContent: 'center',
    padding: 25,
  },
  modalCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    padding: 22,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#0F172A',
    marginBottom: 20,
  },
  modalInput: {
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 10,
    padding: 14,
    marginBottom: 15,
  },
  modalButton: {
    backgroundColor: '#2563EB',
    padding: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  modalButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  cancelButton: {
    textAlign: 'center',
    color: '#64748B',
    marginTop: 17,
    padding: 5,
  },
});

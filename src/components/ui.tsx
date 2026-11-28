import { Pressable, Text, StyleSheet } from 'react-native'
export function Button({ children, onPress, disabled = false, secondary = false }: { children: string; onPress: () => void; disabled?: boolean; secondary?: boolean }) {
  return <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress} style={[s.button, secondary && s.secondary, disabled && { opacity: 0.5 }]}><Text style={[s.label, secondary && { color: '#1c4238' }]}>{children}</Text></Pressable>
}
const s = StyleSheet.create({ button: { backgroundColor: '#245746', paddingVertical: 13, paddingHorizontal: 20, borderRadius: 9, alignSelf: 'flex-start' }, secondary: { backgroundColor: '#e8efeb' }, label: { color: '#fff', fontWeight: '600', fontSize: 16 } })

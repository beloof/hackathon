export interface DiaryMemory {
  id: string
  memory_type: string
  filename: string | null
  content: string
}

export interface DiaryParagraph {
  text: string
  memory: DiaryMemory | null
}

export interface DiaryEntry {
  id: string
  timestamp: number
  paragraphs: DiaryParagraph[]
}

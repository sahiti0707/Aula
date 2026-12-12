"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, BookOpen } from "lucide-react";
import { Modal } from "@/components/ui/modal";
import { useDemo } from "@/components/providers/demo-provider";

export function CreateCourseModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const router = useRouter();
  const { createCourse } = useDemo();
  const [title, setTitle] = useState("");
  const [code, setCode] = useState("");
  const [category, setCategory] = useState("Design");
  const [description, setDescription] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!title.trim() || !code.trim()) return;
    const course = createCourse({ title: title.trim(), code: code.trim().toUpperCase(), category, description: description.trim() || "A new learning experience. Add a course description to help learners understand what they will achieve." });
    setTitle(""); setCode(""); setDescription("");
    onClose();
    router.push(`/courses/${course.id}`);
  }

  return (
    <Modal open={open} onClose={onClose} title="Create a new course" description="Start with the essentials. You can add modules, lessons, and assessments next." size="lg">
      <form className="form-stack" onSubmit={submit}>
        <div className="form-intro-icon"><BookOpen size={24} /></div>
        <div className="form-row">
          <label className="field field-grow"><span>Course title <b>*</b></span><input autoFocus required value={title} onChange={(event) => setTitle(event.target.value)} placeholder="e.g. Design Research Methods" /></label>
          <label className="field field-code"><span>Course code <b>*</b></span><input required value={code} onChange={(event) => setCode(event.target.value)} placeholder="DES 401" maxLength={12} /></label>
        </div>
        <label className="field"><span>Category</span><select value={category} onChange={(event) => setCategory(event.target.value)}><option>Design</option><option>Computer Science</option><option>Business</option><option>Science</option><option>Humanities</option></select></label>
        <label className="field"><span>Short description</span><textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="What will learners be able to do by the end of this course?" rows={4} maxLength={300} /><small className="field-hint">A clear, outcome-focused summary works best. {description.length}/300</small></label>
        <div className="form-note"><span>Draft by default</span><p>Your course won’t be visible to learners until you publish it.</p></div>
        <div className="modal-actions"><button type="button" className="button button-ghost" onClick={onClose}>Cancel</button><button type="submit" className="button button-primary" disabled={!title.trim() || !code.trim()}>Create course<ArrowRight size={16} /></button></div>
      </form>
    </Modal>
  );
}

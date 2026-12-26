"use client";

import { useDemo } from "@/components/providers/demo-provider";
import { cn } from "@/lib/utils";
import { PageHeader } from "@/components/ui/page-header";

export default function CompletionRulesPage() {
  const { role, courses, notify } = useDemo();
  const canManage = role === "faculty" || role === "admin";

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <PageHeader
            eyebrow="Completion rules"
            title="Completion rules"
            description="Define rules for course completion and certification."
          />
          {canManage && (
            <div className="bg-gray-50 rounded-lg p-4 mb-6">
              <h3 className="font-medium mb-2">Completion Rule Settings</h3>
              <p className="text-sm text-muted">
                Configure rules for automatic course completion.
              </p>
              <div className="grid grid-cols-2 gap-4 mt-4">
                <div>
                  <strong>Require all lessons</strong>
                  <p className="text-xs text-muted mt-1">
                    Students must complete all lessons to finish the course.
                  </p>
                </div>
                <div>
                  <strong>Minimum progress threshold</strong>
                  <p className="text-xs text-muted mt-1">
                    Minimum percentage progress required.
                  </p>
                </div>
              </div>
            </div>
          )}
          {role === "student" && (
            <div className="bg-gray-50 rounded-lg p-4 mb-6">
              <h3 className="font-medium mb-2">Your Course Progress</h3>
              <p className="text-sm text-muted">
                Track your completion status across enrolled courses.
              </p>
              <p className="text-xs text-muted">
                Completion rules are set by your instructor or workspace administrator.
              </p>
            </div>
          )}
          {!canManage && role !== "student" && (
            <div className="bg-gray-50 rounded-lg p-4">
              <h3 className="font-medium mb-2">Workspace Settings</h3>
              <p className="text-sm text-muted">
                Completion rule configuration is available to faculty and administrators.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
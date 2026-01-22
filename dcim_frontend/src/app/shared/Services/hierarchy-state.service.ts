import { Injectable } from '@angular/core';

@Injectable({
    providedIn: 'root'
})
export class HierarchyStateService {
    private expandedNodeIds: Set<number> = new Set();
    private selectedNodeId: { id: number, type: string } | null = null;

    constructor() { }

    setExpanded(ids: Set<number>): void {
        this.expandedNodeIds = ids;
    }

    getExpanded(): Set<number> {
        return this.expandedNodeIds;
    }

    addExpanded(id: number): void {
        this.expandedNodeIds.add(id);
    }

    removeExpanded(id: number): void {
        this.expandedNodeIds.delete(id);
    }

    setSelected(id: number | null, type: string | null = null): void {
        if (id !== null && type !== null) {
            this.selectedNodeId = { id, type };
        } else {
            this.selectedNodeId = null;
        }
    }

    getSelected(): { id: number, type: string } | null {
        return this.selectedNodeId;
    }

    clear(): void {
        this.expandedNodeIds.clear();
        this.selectedNodeId = null;
    }
}

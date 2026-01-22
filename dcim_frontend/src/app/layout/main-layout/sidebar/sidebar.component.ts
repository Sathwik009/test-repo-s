import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule, NavigationEnd } from '@angular/router';
import { Subscription, filter } from 'rxjs';

import { MatIconModule } from '@angular/material/icon';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterModule, MatIconModule],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.scss'
})
export class SidebarComponent implements OnInit, OnDestroy {

  isCollapsed = false; // Default to OPEN
  currentRoute = '';
  private routerSubscription!: Subscription;

  apiMenuList: any[] = [];
  menuList: any[] = [];

  constructor(private router: Router) { }

  ngOnInit(): void {
    // Restore state from localStorage
    const storedState = localStorage.getItem('sidebarCollapsed');
    if (storedState !== null) {
      this.isCollapsed = storedState === 'true';
    } else {
      this.isCollapsed = false; // Default open
    }

    this.apiMenuList = this.safeParseArray(localStorage.getItem('menu'));

    if (!this.apiMenuList.length) {
      this.router.navigate(['/login']);
      return;
    }

    this.menuList = this.apiMenuList.map((m: any) => ({
      ...m,
      open: false
    }));

    this.currentRoute = this.router.url;

    this.routerSubscription = this.router.events
      .pipe(filter(event => event instanceof NavigationEnd))
      .subscribe((event: any) => {
        this.currentRoute = event.urlAfterRedirects || event.url;
        this.expandActiveMenu();
      });
  }

  ngOnDestroy(): void {
    this.routerSubscription?.unsubscribe();
  }

  safeParseArray(value: any): any[] {
    try {
      const parsed = value ? JSON.parse(value) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  isActiveSubmenu(sub: any): boolean {
    const submenuPath = '/' + sub.page_url;
    return this.currentRoute.startsWith(submenuPath);
  }

  hasActiveSubmenu(menu: any): boolean {
    return menu.menu_detail?.some((sub: any) => this.isActiveSubmenu(sub));
  }

  expandActiveMenu(): void {
    this.menuList.forEach(menu => {
      if (this.hasActiveSubmenu(menu)) {
        menu.open = true;
      }
    });
  }

  onClickMenu(menu: any, submenu: any): void {
    localStorage.setItem('selectedMenu', JSON.stringify(menu));
    localStorage.setItem('selectedSubMenu', submenu.display_name);
    this.router.navigateByUrl(submenu.page_url);
  }

  toggleSidebar(): void {
    this.isCollapsed = !this.isCollapsed;
    localStorage.setItem('sidebarCollapsed', String(this.isCollapsed));
  }

  onMenuHeaderClick(menu: any): void {
    if (this.isCollapsed) {
      this.isCollapsed = false;
      localStorage.setItem('sidebarCollapsed', 'false');
    }
    menu.open = !menu.open;
  }

  onImageError(menu: any): void {
    menu.iconError = true;
  }

  getFallbackIcon(menu: any): string {
    // Default icons based on menu name if possible, or generic
    const name = (menu?.MenuHeaderName || '').toLowerCase();
    if (name.includes('organization')) return 'domain';
    if (name.includes('server')) return 'dns';
    if (name.includes('stock')) return 'inventory_2';
    return 'folder';
  }
}
